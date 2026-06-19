import asyncio
import logging
import time
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from typing import Any, Awaitable, Callable, Optional

from src.adapters.enles_wiki.agents.team._base.dispatch_plan import (
    DispatchPlan,
    DispatchStep,
    StepStatus,
)
from src.adapters.enles_wiki.agents.team._base.router import MODE_RULES, Router
from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry
from src.adapters.enles_wiki.agents.team.faris.prompts import (
    FARIS_UNDERSTAND_AND_PLAN_PROMPT,
    FARIS_UNDERSTAND_PROMPT,
)
from src.adapters.enles_wiki.agents.team.utils import (
    build_trace_step,
    parse_json_response,
)
from src.app.enles_wiki.agents.team.agent_task import AgentResult, AgentTask
from src.app.enles_wiki.agents.team.sub_agent import SubAgent
from src.app.enles_wiki.services.correction_bank import CorrectionBank
from src.domain.retrieval_plan import QueryMode

logger = logging.getLogger(__name__)


@dataclass
class OrchestrationResult:
    context: list[dict] = field(default_factory=list)
    trace: list[dict] = field(default_factory=list)
    graph_context: dict = field(default_factory=dict)
    review: dict = field(default_factory=dict)
    verification: dict = field(default_factory=dict)
    wiki_summary: str = ""
    diagrams: list[dict] = field(default_factory=list)
    draft_answer: str = ""
    status: str = "success"
    duration_ms: int = 0
    intent: str = "ask"
    is_blocked: bool = False
    block_reason: str = ""


@dataclass
class QueryUnderstanding:
    summary: str = ""
    intent: str = "ask"
    kind: str = "code_question"
    needs_docs: bool = True
    needs_code: bool = True
    needs_file_read: bool = False
    target_file: str = ""
    needs_version_check: bool = False
    needs_diagram: bool = False
    needs_review: bool = False
    needs_fact_check: bool = False
    needs_graph_traverse: bool = False
    search_queries: list[str] = field(default_factory=list)
    entities: list[str] = field(default_factory=list)


@dataclass
class CollectedResults:
    context: list[dict] = field(default_factory=list)
    graph_context: dict = field(default_factory=dict)
    review: dict | None = None
    wiki_summary: str = ""
    diagrams: list[dict] = field(default_factory=list)
    draft_answer: str = ""
    verification: dict | None = None
    external_context: str = ""


_TOOL_LABELS: dict[str, str] = {
    "hybrid_search":            "Searching codebase...",
    "iterative_search":         "Deep searching codebase...",
    "symbol_lookup":            "Looking up symbol...",
    "read_project_file":        "Reading project files...",
    "traverse_graph":           "Analyzing code structure...",
    "find_call_chain":          "Tracing call chain...",
    "map_dependencies":         "Mapping dependencies...",
    "impact_analysis":          "Running impact analysis...",
    "search_wiki":              "Searching documentation...",
    "summarize_docs":           "Summarizing documentation...",
    "web_search":               "Searching the web...",
    "crawl_url":                "Fetching page...",
    "crawl_docs":               "Crawling documentation...",
    "fact_check":               "Fact-checking...",
    "check_registry_versions":  "Checking package versions...",
    "review_code":              "Reviewing code quality...",
    "generate_diagram":         "Generating diagram...",
    "verify_claim":             "Verifying claims...",
    "match_references":         "Verifying answer...",
}


class FarisLeader:
    """Faris — team leader that orchestrates multi-agent collaboration via 7-phase pipeline."""

    name = "Faris"

    def __init__(
        self,
        agents: dict[str, SubAgent],
        skill_registry: SkillRegistry,
        generator,
        correction_bank: CorrectionBank | None = None,
    ):
        self._agents = agents
        self._skills = skill_registry
        self._generator = generator
        self._router = Router(skill_registry, generator)
        self._correction_bank = correction_bank

    async def understand_query(
        self, query: str, mode: QueryMode, memory_context: dict | None = None
    ) -> QueryUnderstanding:
        """Phase 1 only: classify query intent with optional memory context.

        Lightweight call that runs before expensive memory/RAG ops.
        Use this in answer.py to decide if memory context is needed.
        """
        return await self._understand_query(query, mode, memory_context=memory_context)

    async def understand_and_plan(
        self, query: str, mode: QueryMode, memory_context: dict | None = None
    ) -> tuple[QueryUnderstanding, DispatchPlan]:
        correction_context = await self._lookup_corrections(query)
        memory_block = self._build_memory_block(correction_context, memory_context)
        profile = "thinking" if mode == QueryMode.THINKING else "planner"

        prompt = FARIS_UNDERSTAND_AND_PLAN_PROMPT.format(
            memory_context=memory_block,
            query=query,
            mode=mode.value,
            **self._router.plan_prompt_rules(mode.value),
        )

        fallback_understanding = QueryUnderstanding(
            summary=query, search_queries=[query]
        )

        try:
            result = await self._generator.generate(
                query=prompt, name="plan", profile_name=profile
            )
            if result.is_err():
                return fallback_understanding, self._router.fallback_plan(
                    asdict(fallback_understanding), mode.value
                )

            parsed = parse_json_response(result.ok_value, fallback={})
            understanding = self._parse_understanding(
                parsed.get("understanding") or {}, query
            )
            plan = self._router.build_plan_from_dict(
                parsed.get("plan") or {"steps": []},
                asdict(understanding),
                mode.value,
            )
            # An empty plan is only legitimate for pure chat turns.
            if not plan.steps and understanding.kind != "chat":
                plan = self._router.fallback_plan(asdict(understanding), mode.value)
            return understanding, plan
        except Exception as e:
            logger.warning("Combined understand+plan failed: %s", e)
            return fallback_understanding, self._router.fallback_plan(
                asdict(fallback_understanding), mode.value
            )

    async def _lookup_corrections(self, query: str) -> str:
        """Fetch 'lessons learned' from the correction bank (embedding lookup)."""
        if not self._correction_bank:
            return ""
        try:
            corrections = await self._correction_bank.find_similar_corrections(
                query, top_k=3
            )
            if corrections:
                logger.info(f"Found {len(corrections)} similar corrections for query")
                return await self._correction_bank.format_corrections_as_context(
                    corrections
                )
        except Exception as e:
            logger.warning(f"Correction bank lookup failed: {e}")
        return ""

    async def orchestrate(
        self,
        query: str,
        project_id: str,
        mode: QueryMode,
        step_callback: Optional[Callable[[dict], Awaitable[None]]] = None,
        memory_context: dict | None = None,
        pre_understanding: Optional[QueryUnderstanding] = None,
        pre_plan: Optional[DispatchPlan] = None,
    ) -> OrchestrationResult:
        """Execute the 7-phase orchestration pipeline.

        Args:
            pre_understanding: If provided, skip Phase 1 (use this for
                pre-classified queries so Phase 1 LLM call is not duplicated).
            pre_plan: If provided (from understand_and_plan), skip the Phase 2
                planner LLM call as well.
        """
        start_time = time.time()
        trace: list[dict] = []
        self._memory_context = memory_context

        async def emit(step_data: dict):
            trace.append(step_data)
            if step_callback:
                await step_callback(step_data)

        # Phase 1: UNDERSTAND (skip if pre-classified)
        if pre_understanding:
            understanding = pre_understanding
        else:
            await emit(build_trace_step(
                agent_name="Faris", action="understanding",
                label="Analyzing your question...", status="in_progress",
            ))
            correction_context = await self._lookup_corrections(query)
            understanding = await self._understand_query(query, mode, correction_context, memory_context)

        await emit(
            build_trace_step(
                agent_name="Faris",
                action="understanding",
                label=f"Understood: {understanding.summary}",
                status="completed",
                intent=understanding.intent,
                kind=understanding.kind,
                needs_docs=understanding.needs_docs,
                needs_code=understanding.needs_code,
                search_queries=understanding.search_queries,
                entities=understanding.entities,
            )
        )

        # Pure chat turns never dispatch agents — the route answers directly.
        if understanding.kind == "chat":
            return OrchestrationResult(
                trace=trace,
                intent=understanding.intent,
                is_blocked=False,
            )

        # Phase 2: PLAN (skip the planner LLM when a merged plan was provided)
        if pre_plan is not None and pre_plan.steps:
            plan = pre_plan
        else:
            await emit(build_trace_step(
                agent_name="Faris", action="planning",
                label="Building execution plan...", status="in_progress",
            ))
            plan = await self._resolve_plan(understanding, mode, original_query=query)
        await emit(
            build_trace_step(
                agent_name="Faris",
                action="planning",
                label=f"Plan ready: {len(plan.steps)} step(s)",
                status="completed",
                steps=[s.agent_id for s in plan.steps],
            )
        )

        # Phase 3+4: EXECUTE (with optional eval loop for THINKING)
        collected = await self._execute_with_eval_loop(
            plan, understanding, project_id, mode, emit
        )

        draft_answer = ""
        verification = {}

        # Diagrams are produced only when the LLM planner includes a `hwei` step
        # (see _resolve_plan). The plan executor dispatches it and collects the
        # diagrams into `collected.diagrams` — no out-of-band invocation here.

        # Phase 7: FINALIZE
        duration_ms = int((time.time() - start_time) * 1000)

        await emit(
            build_trace_step(
                agent_name="Faris",
                action="synthesizing",
                label="Composing answer...",
                status="in_progress",
            )
        )

        return OrchestrationResult(
            context=collected.context,
            trace=trace,
            graph_context=collected.graph_context,
            review=collected.review,
            verification=verification,
            wiki_summary=collected.wiki_summary,
            diagrams=collected.diagrams,
            draft_answer=draft_answer,
            status="success",
            duration_ms=duration_ms,
            intent=understanding.intent,
        )

    @staticmethod
    def _build_memory_block(
        correction_context: str = "", memory_context: dict | None = None
    ) -> str:
        """Assemble correction-bank lessons + conversation memory for prompts."""
        context_parts = []
        if correction_context:
            context_parts.append(correction_context)
        if memory_context:
            history = memory_context.get("history", [])
            summary = memory_context.get("summary")
            entities_text = memory_context.get("entities_text")
            cross_session = memory_context.get("cross_session", [])
            lines = []
            if summary:
                lines.append(f"Conversation summary so far: {summary}")
            if entities_text:
                lines.append(f"Known context about user/entities:\n{entities_text}")
            if cross_session:
                lines.append("Relevant memories from other sessions:")
                for c in cross_session:
                    lines.append(f"- [relevance: {c.get('relevance', 0):.2f}] {c.get('role', '')}: {c.get('content', '')}")
            if history:
                for m in history[-10:]:
                    if isinstance(m, dict):
                        role = m.get("role", "")
                        content = (m.get("content") or "")[:300]
                    else:
                        role = getattr(m, "role", "")
                        content = (getattr(m, "content", "") or "")[:300]
                    lines.append(f"{role}: {content}")
            if lines:
                context_parts.append(
                    "<conversation_context>\n" + "\n".join(lines) + "\n</conversation_context>"
                )
        return "\n\n".join(context_parts)

    @staticmethod
    def _parse_understanding(parsed: dict, query: str) -> QueryUnderstanding:
        """Map a parsed understanding dict onto QueryUnderstanding with defaults."""
        return QueryUnderstanding(
            summary=parsed.get("summary", query) or query,
            intent=parsed.get("intent", "ask"),
            kind=parsed.get("kind", "code_question"),
            needs_docs=parsed.get("needs_docs", True),
            needs_code=parsed.get("needs_code", True),
            needs_file_read=bool(parsed.get("needs_file_read", False)),
            target_file=parsed.get("target_file", "") or "",
            needs_version_check=bool(parsed.get("needs_version_check", False)),
            needs_diagram=bool(parsed.get("needs_diagram", False)),
            needs_review=bool(parsed.get("needs_review", False)),
            needs_fact_check=bool(parsed.get("needs_fact_check", False)),
            needs_graph_traverse=bool(parsed.get("needs_graph_traverse", False)),
            search_queries=parsed.get("search_queries") or [query],
            entities=parsed.get("entities", []),
        )

    async def _understand_query(
        self, query: str, mode: QueryMode, correction_context: str = "", memory_context: dict | None = None
    ) -> QueryUnderstanding:
        """Phase 1: LLM query understanding with kind classification."""
        profile = "thinking" if mode == QueryMode.THINKING else "fast_lite"
        memory_block = self._build_memory_block(correction_context, memory_context)
        prompt = FARIS_UNDERSTAND_PROMPT.format(
            query=query,
            memory_context=memory_block,
        )

        try:
            result = await self._generator.generate(
                query=prompt,
                name="plan",
                profile_name=profile,
            )
            if result.is_err():
                return QueryUnderstanding(
                    summary=query,
                    search_queries=[query],
                )

            parsed = parse_json_response(
                result.ok_value,
                fallback={"summary": query, "intent": "ask", "search_queries": [query]},
            )
            return self._parse_understanding(parsed, query)
        except Exception as e:
            logger.warning("Query understanding failed: %s", e)
            return QueryUnderstanding(
                summary=query,
                search_queries=[query],
            )

    async def _resolve_plan(
        self,
        understanding: QueryUnderstanding,
        mode: QueryMode,
        original_query: str = "",
    ) -> DispatchPlan:
        """Phase 2: resolve the dispatch plan via the LLM planner (both modes).

        Faris (the LLM planner) is the single authority on which agents run. It
        receives the full agent roster + capabilities, the query understanding
        (intent, needs_* hints, entities) and the per-mode constraints, then
        returns the complete plan — including a diagram step only when the query
        warrants one. Keyword routing and flag→agent heuristics were removed;
        ``_fallback_plan`` (inside ``llm_plan``) is the only non-LLM path, used
        when the generator is unavailable or the plan fails validation.
        """
        result = await self._router.llm_plan(
            query=understanding.summary,
            understanding=asdict(understanding),
            mode=mode.value,
        )
        return result.plan

    async def _execute_with_eval_loop(
        self,
        plan: DispatchPlan,
        understanding: QueryUnderstanding,
        project_id: str,
        mode: QueryMode,
        emit: Callable,
    ) -> CollectedResults:
        """Execute plan with optional quality evaluation loop."""
        rules = MODE_RULES.get(mode.value, MODE_RULES["fast"])
        collected = CollectedResults()

        for round_num in range(rules["max_rounds"] + 1):
            await self._execute_plan(plan, collected, project_id, mode, emit)

            if mode == QueryMode.FAST or round_num >= rules["max_rounds"]:
                break

            # Bypass Sett review entirely when retrieval has already produced
            # ample context — running a heavyweight LLM judge to second-guess
            # 5+ relevant snippets is wasted latency.
            if len(collected.context) >= 5:
                logger.info(
                    "Skipping Sett review: %d snippets already collected (>= 5 threshold)",
                    len(collected.context),
                )
                break

            sett = self._agents.get("sett")
            if not sett:
                break

            sett_task = AgentTask(
                agent_name="Sett",
                query=understanding.summary,
                context={
                    "snippets": collected.context[:15],
                    "graph_context": collected.graph_context,
                },
                project_id=project_id,
                mode=mode,
            )
            sett_result = await sett.execute(sett_task)
            if sett_result.trace_step:
                await emit(sett_result.trace_step)
            collected.review = sett_result.output

            score = sett_result.output.get("quality_score", 0)
            # Lower threshold so a "decent" review still exits early.
            # Sett tends to score conservatively (3-5) even on adequate context.
            if score >= 4.0:
                break

            highlights = self._build_highlights(collected)
            routing_result = await self._router.replan(
                understanding=asdict(understanding),
                review=sett_result.output,
                round_num=round_num + 1,
                mode=mode.value,
                previous_plan=plan,
                highlights=highlights,
            )
            plan = routing_result.plan

        return collected

    async def _execute_plan(
        self,
        plan: DispatchPlan,
        collected: CollectedResults,
        project_id: str,
        mode: QueryMode,
        emit: Callable,
    ):
        """Execute dispatch plan with group-based parallel execution."""
        groups: dict[int, list[DispatchStep]] = defaultdict(list)
        for step in plan.steps:
            groups[step.group].append(step)

        for group_num in sorted(groups.keys()):
            group_steps = groups[group_num]
            coros = [
                self._execute_step(s, collected, project_id, mode, emit)
                for s in group_steps
            ]
            results = await asyncio.gather(*coros, return_exceptions=True)

            for step, result in zip(group_steps, results):
                if isinstance(result, Exception):
                    step.status = StepStatus.failed
                    await self._handle_step_failure(
                        step, result, collected, project_id, mode, emit
                    )
                else:
                    step.status = StepStatus.completed
                    self._merge_result(collected, result)

    async def _execute_step(
        self,
        step: DispatchStep,
        collected: CollectedResults,
        project_id: str,
        mode: QueryMode,
        emit: Callable,
    ) -> AgentResult:
        """Execute a single dispatch step via the corresponding agent."""
        agent = self._agents.get(step.agent_id)
        if not agent:
            logger.warning("Unknown agent_id: %s", step.agent_id)
            return AgentResult(agent_name=step.agent_id, status="skipped", output={})

        step.status = StepStatus.running
        await emit(build_trace_step(
            agent_name=agent.name,
            action=step.tool,
            label=_TOOL_LABELS.get(step.tool, f"{step.tool}..."),
            status="in_progress",
        ))

        context = dict(step.inputs)
        context["tool"] = step.tool
        if step.agent_id == "gnar":
            context.setdefault("entities", [step.inputs.get("query", "")])
        if step.agent_id == "hwei":
            context["snippets"] = collected.context
            context["graph_context"] = collected.graph_context
            context.setdefault("intent", step.inputs.get("query", ""))
        if step.agent_id == "sett":
            context["snippets"] = collected.context[:15]
            context["graph_context"] = collected.graph_context
        if step.agent_id == "shen":
            context["draft_answer"] = collected.draft_answer or ""
            context["snippets"] = collected.context
        if step.agent_id == "zoe":
            context.setdefault("query", step.inputs.get("query", ""))

        task = AgentTask(
            agent_name=agent.name,
            query=step.inputs.get("query", ""),
            context=context,
            project_id=project_id,
            mode=mode,
            progress_callback=emit,
        )
        result = await agent.execute(task)
        if result.trace_step:
            await emit(result.trace_step)
        return result

    def _merge_result(self, collected: CollectedResults, result: AgentResult):
        """Merge agent output into collected results based on output type."""
        from src.app.enles_wiki.agents.team.schemas import (
            ZedOutput,
            GnarOutput,
            TrisOutput,
            SettOutput,
            HweiOutput,
            ShenOutput,
            ZoeOutput,
        )

        output = result.output

        if isinstance(output, ZedOutput):
            collected.context.extend(output.snippets)
        elif isinstance(output, GnarOutput):
            collected.graph_context = {
                "nodes": collected.graph_context.get("nodes", [])
                + output.graph_context.get("nodes", []),
                "edges": collected.graph_context.get("edges", [])
                + output.graph_context.get("edges", []),
                "call_chains": output.call_chains,
                "modules": output.modules,
            }
            if output.snippets:
                collected.context.extend(output.snippets)
        elif isinstance(output, TrisOutput):
            if output.wiki_summary:
                collected.wiki_summary = output.wiki_summary
        elif isinstance(output, SettOutput):
            collected.review = output.model_dump()
        elif isinstance(output, HweiOutput):
            collected.diagrams = [d.model_dump() for d in output.diagrams]
        elif isinstance(output, ShenOutput):
            collected.verification = output.model_dump()
        elif isinstance(output, ZoeOutput):
            if output.external_context:
                collected.context.append(
                    {
                        "code_text": output.external_context,
                        "file_path": "external-web-search",
                        "source": "zoe",
                    }
                )
        elif isinstance(output, dict):
            if result.agent_name == "Zed":
                collected.context.extend(output.get("snippets", []))
            elif result.agent_name == "Gnar":
                existing_nodes = collected.graph_context.get("nodes", [])
                existing_edges = collected.graph_context.get("edges", [])
                existing_nodes.extend(output.get("nodes", []))
                existing_edges.extend(output.get("edges", []))
                collected.graph_context = {
                    "nodes": existing_nodes,
                    "edges": existing_edges,
                    "call_chains": output.get("call_chains", []),
                    "modules": output.get("modules", []),
                }
                gnar_snippets = output.get("snippets", [])
                if gnar_snippets:
                    collected.context.extend(gnar_snippets)
            elif result.agent_name == "Tris":
                collected.wiki_summary = output.get("wiki_summary", "")
            elif result.agent_name == "Sett":
                collected.review = output
            elif result.agent_name == "Hwei":
                collected.diagrams = output.get("diagrams", [])

    async def _handle_step_failure(
        self,
        step: DispatchStep,
        error: Exception,
        collected: CollectedResults,
        project_id: str,
        mode: QueryMode,
        emit: Callable,
    ):
        """Handle step failure with retry and escalation fallback."""
        fallback = self._skills.get_fallback_policy(step.agent_id)

        if fallback and fallback.retry.enabled and step.attempt < fallback.retry.max:
            step.attempt += 1
            step.status = StepStatus.pending
            if fallback.retry.backoff_ms > 0:
                await asyncio.sleep(fallback.retry.backoff_ms / 1000)
            await emit(
                build_trace_step(
                    agent_name="Faris",
                    action="retrying",
                    label=f"Retrying {step.agent_id} (attempt {step.attempt})",
                    status="in_progress",
                )
            )
            try:
                result = await self._execute_step(
                    step, collected, project_id, mode, emit
                )
                step.status = StepStatus.completed
                self._merge_result(collected, result)
                return
            except Exception:
                pass

        if fallback:
            for esc in fallback.escalate_to:
                esc_agent = self._agents.get(esc.agent_id)
                if not esc_agent:
                    continue
                esc_task = self._transform_task(
                    step, esc.strategy, collected, project_id, mode
                )
                try:
                    esc_result = await esc_agent.execute(esc_task)
                    if (
                        esc_result.status in ("success", "completed")
                        and esc_result.trace_step
                    ):
                        await emit(esc_result.trace_step)
                    step.status = StepStatus.completed
                    self._merge_result(collected, esc_result)
                    await emit(
                        build_trace_step(
                            agent_name="Faris",
                            action="escalation",
                            label=f"{step.agent_id} failed -> escalated to {esc.agent_id} ({esc.strategy})",
                            status="completed",
                        )
                    )
                    return
                except Exception:
                    continue

        step.status = StepStatus.failed
        await emit(
            build_trace_step(
                agent_name="Faris",
                action="escalation_failed",
                label=f"{step.agent_id} failed, all escalations exhausted",
                status="failed",
                error=str(error),
            )
        )

    async def _draft_answer(
        self, understanding: QueryUnderstanding, collected: CollectedResults
    ) -> str:
        """Phase 5: LLM draft answer synthesis (THINKING only)."""
        prompt = f"You are EnlesWiki, an AI assistant specializing in source code analysis.\n\nBased on the following context, draft a comprehensive answer to: {understanding.summary}\n\n"
        prompt += f"Code snippets: {len(collected.context)} found\n"
        if collected.graph_context:
            prompt += (
                f"Graph data: {len(collected.graph_context.get('nodes', []))} nodes\n"
            )
        if collected.wiki_summary:
            prompt += f"Wiki summary: {collected.wiki_summary[:500]}\n"

        try:
            result = await self._generator.generate(
                query=prompt, name="answer", profile_name="thinking"
            )
            if result.is_ok():
                return result.ok_value
        except Exception:
            pass
        return ""

    async def _verify_answer(
        self,
        draft: str,
        snippets: list[dict],
        project_id: str,
        mode: QueryMode,
        emit: Callable,
    ) -> dict:
        """Phase 6: Shen fact-checks the draft answer (THINKING only)."""
        shen = self._agents.get("shen")
        if not shen:
            return {}

        try:
            shen_task = AgentTask(
                agent_name="Shen",
                query="Fact-check draft answer",
                context={"draft_answer": draft, "snippets": snippets},
                project_id=project_id,
                mode=mode,
            )
            shen_result = await shen.execute(shen_task)
            if shen_result.trace_step:
                await emit(shen_result.trace_step)
            return shen_result.output
        except Exception:
            return {}

    def _build_highlights(self, collected: CollectedResults) -> dict:
        """Build summary highlights for replanning context."""
        top_files = list({s.get("file_path") for s in collected.context[:10]})
        graph_summary = collected.graph_context.get("summary", "")
        return {
            "top_files": top_files,
            "snippet_count": len(collected.context),
            "graph_nodes_found": len(collected.graph_context.get("nodes", [])),
            "graph_summary": graph_summary[:200],
            "wiki_available": bool(collected.wiki_summary),
        }

    def _transform_task(
        self,
        step: DispatchStep,
        strategy: str,
        collected: CollectedResults,
        project_id: str = "",
        mode: QueryMode = QueryMode.FAST,
    ) -> AgentTask:
        """Transform a failed step's task for escalation."""
        base_context = dict(step.inputs)

        if strategy == "locate_symbol_then_retry":
            return AgentTask(
                agent_name=step.agent_id,
                query=step.inputs.get("query", ""),
                context={
                    "strategy": "locate_symbol",
                    "original_query": step.inputs.get("query", ""),
                },
                project_id=project_id,
                mode=mode,
            )
        elif strategy == "broaden_query":
            base_context["broaden"] = True
            base_context["top_k"] = base_context.get("top_k", 5) * 2
        elif strategy == "search_docs_for_hints":
            base_context["intent"] = "hint_search"

        return AgentTask(
            agent_name=step.agent_id,
            query=step.inputs.get("query", ""),
            context=base_context,
            project_id=project_id,
            mode=mode,
        )
