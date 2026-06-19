import json
import logging
import time
import asyncio

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from src.api.schemas.chat import ChatQueryRequest
from src.dependencies import (
    get_unit_of_work,
    get_enles_generator,
    get_faris_leader,
    get_session_graph_repository,
    get_citation_service,
    get_citation_graph_service,
    get_project_context_service,
    get_memory_service,
    get_qdrant_storage,
    get_gemini_provider,
    get_neo4j_agent_memory_client,
)
from src.app.services.memory_service import MemoryService
from src.app.enles_wiki.services.usage_context import set_usage_context
from src.api.auth import get_current_user_id
from src.adapters.enles_wiki.prompts.answer_prompt import format_code_context
from src.app.use_cases.chat.prepare_chat_session import (
    PrepareChatSessionUseCase,
    PrepareChatSessionCommand,
)
from src.app.use_cases.chat.save_chat_messages import (
    SaveChatMessagesUseCase,
    SaveChatMessagesCommand,
)

logger = logging.getLogger(__name__)

router = APIRouter()

_DIAGRAM_PLACEHOLDER = "[DIAGRAM]"
_PLACEHOLDER_LEN = len(_DIAGRAM_PLACEHOLDER)


async def _stream_inject_diagrams(
        token_stream,
        diagrams: list[dict],
):
    """
    Async generator that wraps a token stream and replaces [DIAGRAM]
    placeholders with the pre-generated mermaid code blocks from Hwei.

    Buffers the last N chars to detect partial placeholders split across tokens.
    """
    diagram_queue = [
        d.get("mermaid_code", "") for d in diagrams if d.get("mermaid_code")
    ]
    diagram_idx = 0
    buf = ""
    placeholder = _DIAGRAM_PLACEHOLDER
    p_len = _PLACEHOLDER_LEN

    async for token in token_stream:
        buf += token

        # Process complete placeholders in buffer
        while placeholder in buf:
            idx = buf.index(placeholder)
            before = buf[:idx]
            buf = buf[idx + p_len:]

            if before:
                yield before

            # Inject mermaid block
            if diagram_idx < len(diagram_queue):
                mermaid_code = diagram_queue[diagram_idx]
                diagram_idx += 1
                yield f"\n```mermaid\n{mermaid_code}\n```\n"
            # If no diagram available, silently remove placeholder

        # Hold back any partial placeholder at the tail of the buffer
        for i in range(min(p_len - 1, len(buf)), 0, -1):
            if buf.endswith(placeholder[:i]):
                safe = buf[:-i]
                buf = buf[-i:]
                if safe:
                    yield safe
                break
        else:
            if buf:
                yield buf
            buf = ""

    # Flush remaining
    if buf:
        # Final flush — if buffer ends with [DIAGRAM] with no diagram left, strip it
        yield buf.replace(placeholder, "")


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


class _SuggestionStreamFilter:
    """Hold the trailing SUGGESTED_QUESTIONS block out of the token stream.

    The answer prompt asks the model to append the block at the end of the
    answer. Streaming it to the client renders it inside the chat bubble and
    then visibly "jumps" out when the done event re-emits it as chips — so
    the route feeds every chunk through this filter and only streams the
    visible part. ``full_text`` keeps the raw model output for parsing.
    """

    import re as _re

    _HEADER_RE = _re.compile(r"#+\s*\*?SUGGESTED_QUESTIONS", _re.IGNORECASE)
    # Longest plausible header prefix that can straddle a chunk boundary.
    _HOLDBACK = 32

    def __init__(self):
        self.full_text = ""
        self._pending = ""
        self._suppressing = False

    def feed(self, chunk: str) -> str:
        """Accumulate a chunk and return the part safe to stream now."""
        self.full_text += chunk
        if self._suppressing:
            return ""
        self._pending += chunk
        match = self._HEADER_RE.search(self._pending)
        if match:
            visible = self._pending[: match.start()]
            self._pending = ""
            self._suppressing = True
            return visible
        if len(self._pending) > self._HOLDBACK:
            visible = self._pending[: -self._HOLDBACK]
            self._pending = self._pending[-self._HOLDBACK:]
            return visible
        return ""

    def flush(self) -> str:
        """Release the held tail once the stream ends without a header."""
        if self._suppressing:
            return ""
        visible, self._pending = self._pending, ""
        return visible


def _parse_suggested_questions(answer: str) -> tuple[str, list[str]]:
    """Extract and strip ## SUGGESTED_QUESTIONS from answer text."""
    import re

    # Match ## SUGGESTED_QUESTIONS with optional colon/bold, optional blank lines,
    # then numbered lines (1. ...) — handles blank lines after header gracefully.
    pattern = r"#+\s*\*?SUGGESTED_QUESTIONS\*?\s*:?\s*\n\s*\n?((?:\d+[\.\)]\s+.+\n?)+)"
    match = re.search(pattern, answer, re.IGNORECASE)
    if not match:
        return answer, []

    questions_block = match.group(1)
    questions = []
    for line in questions_block.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        cleaned = re.sub(r"^\d+[\.\)]\s*", "", line)
        if cleaned:
            questions.append(cleaned)

    cleaned_answer = answer[: match.start()].rstrip() + answer[match.end():]
    return cleaned_answer, questions[:3]


def _build_formatted_context(
        context: list[dict],
        graph_context: dict,
        wiki_summary: str,
) -> str:
    """
    Format retrieval context, graph relationships, and wiki summary into an LLM prompt string.

    Args:
        context: Code snippets from retrieval.
        graph_context: Graph nodes and edges from Gnar agent.
        wiki_summary: Project-level wiki summary from Tris agent.

    Returns:
        Formatted context string for the answer prompt.
    """
    code_items = [
        c
        for c in context
        if not c.get("file_path", "").startswith("wiki:")
           and not c.get("node_id", "").startswith("doc_")
    ]
    formatted = format_code_context(code_items)

    if graph_context:
        graph_parts = []
        nodes = graph_context.get("nodes", [])
        if nodes:
            graph_parts.append("=== CODE GRAPH ===")
            for n in nodes[:20]:
                if not isinstance(n, dict):
                    continue
                nid = n.get("node_id", "") or n.get("id", "")
                fp = n.get("file_path", "")
                if nid.startswith("doc_") or fp.startswith("wiki:"):
                    continue
                graph_parts.append(f"- {n.get('type', '')} {n.get('name', '')} ({fp})")
        edges = graph_context.get("edges", [])
        if edges:
            graph_parts.append("=== RELATIONSHIPS ===")
            for e in edges[:20]:
                if isinstance(e, dict):
                    graph_parts.append(
                        f"- {e.get('source', '')} --[{e.get('type', '')}]--> {e.get('target', '')}"
                    )
        if graph_parts:
            separator = "\n\n" if formatted else ""
            formatted += separator + "\n".join(graph_parts)

    if wiki_summary:
        formatted += f"\n\n=== PROJECT KNOWLEDGE ===\n{wiki_summary}"

    return formatted


@router.post("/answer")
async def graph_rag_answer(
        request: Request,
        payload: ChatQueryRequest,
        user_id=Depends(get_current_user_id),
        unit_of_work=Depends(get_unit_of_work),
        project_context_service=Depends(get_project_context_service),
):
    # Rate limiting handled centrally by RateLimitMiddleware.
    async def event_stream():
        project_context_task = None
        orchestrate_task = None
        try:
            start_time = time.time()
            # Attribute every nested LLM call (classify, plan, answer, agents)
            # in this request to the acting user and project.
            set_usage_context(user_id=user_id, repo_id=payload.project_id)

            # 1. Validate access and prepare session
            prepare_uc = PrepareChatSessionUseCase(unit_of_work)
            session_result = await prepare_uc.execute(
                PrepareChatSessionCommand(
                    user_id=user_id,
                    project_id=payload.project_id,
                    query=payload.query,
                    session_id=payload.session_id,
                )
            )
            if session_result.is_err():
                yield _sse("error", {"message": session_result.err_value.message})
                return
            session_id = session_result.ok_value.session_id
            session_title = session_result.ok_value.session_title

            # 2. Real query: fetch memory context early (for classification and orchestration)
            memory_service: MemoryService = get_memory_service()
            memory_context = await memory_service.get_memory_context(
                session_id,
                query=payload.query,
                project_id=payload.project_id,
            )

            # 3. Classify query AND build the dispatch plan in ONE LLM call
            # (two sequential calls here used to add a full provider round-trip).
            orchestrator = get_faris_leader()
            understanding, dispatch_plan = await orchestrator.understand_and_plan(
                query=payload.query,
                mode=payload.mode,
                memory_context=memory_context,
            )

            # 4. For chat/greeting — respond directly, skip RAG + indexing
            if understanding.kind == "chat":
                generator = get_enles_generator()
                chat_answer = ""
                suggestion_filter = _SuggestionStreamFilter()
                try:
                    raw_stream = generator.astream_answer(
                        query=payload.query,
                        context="",
                        project_overview="",
                        profile_name=payload.mode.value,
                        memory_context=None,
                        user_id=user_id,
                        repo_id=payload.project_id,
                    )
                    async for chunk in raw_stream:
                        visible = suggestion_filter.feed(chunk)
                        if visible:
                            chat_answer += visible
                            yield _sse("token", {"content": visible})
                    tail = suggestion_filter.flush()
                    if tail:
                        chat_answer += tail
                        yield _sse("token", {"content": tail})
                except Exception as llm_error:
                    logger.error("Chat LLM streaming error: %s", llm_error)
                    yield _sse("error", {"message": "AI service error"})
                    return

                duration_ms = int((time.time() - start_time) * 1000)
                # Questions come from the raw model output; the visible answer
                # never contained the block thanks to the stream filter.
                _, suggested_questions = _parse_suggested_questions(
                    suggestion_filter.full_text
                )
                chat_answer = chat_answer.rstrip()
                yield _sse(
                    "done",
                    {
                        "session_id": session_id,
                        "session_title": session_title,
                        "duration_ms": duration_ms,
                        "suggested_questions": suggested_questions,
                    },
                )
                # Persist chat exchange (skip vector indexing — no project_id context)
                save_uc = SaveChatMessagesUseCase(unit_of_work)
                await save_uc.execute(
                    SaveChatMessagesCommand(
                        session_id=session_id,
                        query=payload.query,
                        answer=chat_answer,
                        context=[],
                        diagrams=[],
                        project_id="",
                    )
                )
                return

            # 5. Start project context fetch in parallel with orchestration
            project_context_task = asyncio.create_task(
                project_context_service.get_project_context(payload.project_id)
            )

            # 6. Run orchestrator (with pre-classified understanding)
            step_queue: asyncio.Queue = asyncio.Queue()

            async def on_step(step_data: dict):
                await step_queue.put(step_data)

            orchestrate_task = asyncio.create_task(
                orchestrator.orchestrate(
                    query=payload.query,
                    project_id=payload.project_id,
                    mode=payload.mode,
                    memory_context=memory_context,
                    step_callback=on_step,
                    pre_understanding=understanding,
                    pre_plan=dispatch_plan,
                )
            )

            while not orchestrate_task.done():
                try:
                    step_data = await asyncio.wait_for(step_queue.get(), timeout=0.1)
                    event_type = step_data.pop("type", "step")
                    yield _sse(event_type, step_data)
                except asyncio.TimeoutError:
                    continue

            while not step_queue.empty():
                step_data = step_queue.get_nowait()
                event_type = step_data.pop("type", "step")
                yield _sse(event_type, step_data)

            result = orchestrate_task.result()
            context = result.context
            graph_context = result.graph_context
            wiki_summary = result.wiki_summary
            diagrams = result.diagrams
            is_blocked = result.is_blocked

            if is_blocked:
                yield _sse(
                    "error",
                    {
                        "message": "Sorry, I can only assist with questions related to this project and software engineering."
                    },
                )
                return

            # 7. Stream answer tokens; inject Hwei mermaid blocks at [DIAGRAM] placeholders
            generator = get_enles_generator()
            formatted_context = _build_formatted_context(
                context, graph_context, wiki_summary
            )
            project_overview = await project_context_task
            full_answer = ""
            diagram_yielded = False

            suggestion_filter = _SuggestionStreamFilter()
            try:
                raw_stream = generator.astream_answer(
                    query=payload.query,
                    context=formatted_context,
                    project_overview=project_overview,
                    profile_name=payload.mode.value,
                    memory_context=memory_context,
                    user_id=user_id,
                    repo_id=payload.project_id,
                )
                async for chunk in _stream_inject_diagrams(raw_stream, diagrams):
                    visible = suggestion_filter.feed(chunk)
                    if visible:
                        full_answer += visible
                        yield _sse("token", {"content": visible})
                tail = suggestion_filter.flush()
                if tail:
                    full_answer += tail
                    yield _sse("token", {"content": tail})
            except Exception as llm_error:
                logger.error("LLM streaming error: %s", llm_error)
                error_msg = str(llm_error)
                if (
                        "model" in error_msg.lower()
                        or "400" in error_msg
                        or "invalid_request_error" in error_msg
                ):
                    yield _sse("error", {"message": "AI service error"})
                else:
                    yield _sse("error", {"message": error_msg})
                return

            # Fallback: emit diagram SSE for DB persistence (SaveChatMessagesUseCase)
            # Visual rendering comes from the injected mermaid tokens above.
            if diagrams and not diagram_yielded:
                yield _sse("diagram", {"diagrams": diagrams})

            duration_ms = int((time.time() - start_time) * 1000)

            # 4. Build and enrich citations
            citation_service = get_citation_service()
            all_citations = citation_service.build(context, graph_context)
            all_citations = await citation_service.enrich(
                all_citations, payload.project_id
            )
            yield _sse("context", {"citations": all_citations})

            # 5. Signal completion before persistence so the client unblocks
            # immediately; questions come from the raw model output held back
            # by the stream filter.
            _, suggested_questions = _parse_suggested_questions(
                suggestion_filter.full_text
            )
            full_answer = full_answer.rstrip()
            yield _sse(
                "done",
                {
                    "session_id": session_id,
                    "session_title": session_title,
                    "duration_ms": duration_ms,
                    "suggested_questions": suggested_questions,
                },
            )

            # 6. Persist the exchange to chat history
            save_uc = SaveChatMessagesUseCase(
                unit_of_work,
                vector_storage=get_qdrant_storage(),
                embedding_provider=get_gemini_provider(),
                memory_client=get_neo4j_agent_memory_client(),
            )
            await save_uc.execute(
                SaveChatMessagesCommand(
                    session_id=session_id,
                    query=payload.query,
                    answer=full_answer,
                    context=all_citations,
                    diagrams=diagrams or [],
                    project_id=payload.project_id,
                )
            )

            # 7. Dispatch async evaluation for self-learning
            try:
                from src.adapters.services.workers.celery.task_queues.learning_task_queue import (
                    evaluate_answer_task,
                )

                evaluate_answer_task.delay(
                    query=payload.query,
                    answer=full_answer,
                    context=[
                        c if isinstance(c, dict) else dict(c)
                        for c in all_citations[:10]
                    ],
                    message_id="",
                    session_id=session_id or "",
                    repo_id=payload.project_id,
                    user_id=user_id,
                    mode=payload.mode.value,
                )
            except Exception as eval_err:
                logger.warning(f"Failed to dispatch evaluation task: {eval_err}")

            # 8. Update session summary asynchronously
            try:
                await memory_service.update_summary(session_id)
            except Exception as sum_err:
                logger.warning(f"Failed to dispatch memory summary: {sum_err}")

        except Exception as e:
            logger.error("SSE streaming error: %s", e)
            yield _sse("error", {"message": str(e), "step": None})
        finally:
            # A client disconnect (user pressed stop) cancels this generator;
            # stop the detached orchestration tasks too so agent/LLM work
            # doesn't keep running — and getting persisted — unattended.
            for task in (orchestrate_task, project_context_task):
                if task is not None and not task.done():
                    task.cancel()

    return StreamingResponse(event_stream(), media_type="text/event-stream")
