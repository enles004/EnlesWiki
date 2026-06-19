import json
import logging
import datetime
from typing import Optional, Any, AsyncGenerator

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from config import LLMConfig
from libs.result import Result, Error, Return
from src.app.enles_wiki.generator import Generator
from src.domain.semantic_metadata import ChunkFacts, SemanticMetadata

from src.adapters.enles_wiki.prompts.answer_prompt import (
    build_enhanced_prompt,
    build_simple_prompt,
    format_code_context,
)
from src.adapters.enles_wiki.prompts.intent_classifier import INTENT_CLASSIFIER_PROMPT
from src.adapters.enles_wiki.prompts.overview_prompt import (
    OVERVIEW_SYSTEM_PROMPT,
    OVERVIEW_USER_PROMPT,
)
from src.adapters.enles_wiki.prompts.metadata_prompt import METADATA_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class EnlesGenerator(Generator):
    def __init__(self, setting: LLMConfig, cost_tracker=None):
        super().__init__(setting)
        self._llm_cache: dict[str, ChatOpenAI] = {}
        self._cost_tracker = cost_tracker

    def _get_llm(
        self,
        profile_name: str | None = None,
        streaming: bool = False,
    ) -> ChatOpenAI:
        if profile_name:
            profile = self.setting.get_profile(profile_name)
            model = profile.model
            temperature = profile.temperature
            max_tokens = profile.max_tokens
            api_base = profile.api_base or self.setting.api_base
            api_key = profile.api_key or self.setting.api_key
        else:
            model = self.setting.model
            temperature = self.setting.temperature
            max_tokens = self.setting.max_tokens
            api_base = self.setting.api_base
            api_key = self.setting.api_key

        cache_key = (
            f"{model}:{temperature}:{max_tokens}:{streaming}:{api_base}:{api_key}"
        )

        if cache_key not in self._llm_cache:
            logger.info(
                f"Creating LLM: model={model}, base_url={api_base}, "
                f"streaming={streaming}"
            )
            self._llm_cache[cache_key] = ChatOpenAI(
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                api_key=api_key,
                base_url=api_base,
                streaming=streaming,
                # Emit usage_metadata on the final stream chunk so streamed
                # answers can be cost-tracked like non-streamed ones.
                stream_usage=streaming,
            )
        return self._llm_cache[cache_key]

    async def _track_usage(
        self,
        response,
        purpose: str,
        user_id: str | None = None,
        repo_id: str | None = None,
    ):
        if self._cost_tracker:
            await self._cost_tracker.track_from_response(
                response=response,
                purpose=purpose,
                user_id=user_id,
                repo_id=repo_id,
            )

    async def generate(
        self,
        query: str,
        language: str = "Vietnamese",
        context: Optional[str | list[dict]] = None,
        name: Optional[str] = None,
        profile_name: str | None = None,
    ) -> Result[Any, Error]:
        command = name or "answer"
        if command == "classify" and not profile_name:
            profile_name = "fast_lite"
        llm = self._get_llm(profile_name=profile_name)

        if command == "classify":
            return await self._classify(query, llm=llm)
        elif command == "overview":
            return await self._overview(query, context, language, llm=llm)
        elif command == "answer":
            return await self._answer(query, context, language, llm=llm)
        elif command == "arch_analysis":
            return await self._answer(query, context, language, llm=llm)
        elif command in ("plan", "followup_queries", "analyze"):
            try:
                response = await llm.ainvoke(query)
                await self._track_usage(response, purpose=command)
                return Return.ok(response.content)
            except Exception as e:
                logger.error(f"{command} generation failed: {e}")
                return Return.err(Error(code=f"{command}_error", message=str(e)))
        else:
            return Return.err(
                Error(code="unknown_command", message=f"Unknown command: {command}")
            )

    async def astream_answer(
        self,
        query: str,
        context: str,
        profile_name: str = "fast",
        project_overview: str = "",
        memory_context: dict | None = None,
        user_id: str | None = None,
        repo_id: str | None = None,
    ) -> AsyncGenerator[str, None]:
        llm = self._get_llm(profile_name=profile_name, streaming=True)
        current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        full_prompt = build_simple_prompt(
            query=query,
            context=context,
            project_overview=project_overview,
            current_time=current_time,
            memory_context=memory_context,
        )

        messages = [HumanMessage(content=full_prompt)]
        usage = None
        model_name = getattr(llm, "model_name", None) or "unknown"
        async for chunk in llm.astream(messages):
            chunk_usage = getattr(chunk, "usage_metadata", None)
            if chunk_usage:
                usage = chunk_usage
            chunk_meta = getattr(chunk, "response_metadata", None) or {}
            if chunk_meta.get("model_name"):
                model_name = chunk_meta["model_name"]
            if chunk.content:
                yield chunk.content

        # The usage chunk arrives with empty content at the end of the stream.
        if usage and self._cost_tracker:
            await self._cost_tracker.track(
                purpose="answer",
                model=model_name.split("/")[-1],
                prompt_tokens=(
                    usage.get("input_tokens", 0)
                    if isinstance(usage, dict)
                    else getattr(usage, "input_tokens", 0)
                ),
                completion_tokens=(
                    usage.get("output_tokens", 0)
                    if isinstance(usage, dict)
                    else getattr(usage, "output_tokens", 0)
                ),
                user_id=user_id,
                repo_id=repo_id,
            )

    async def _classify(
        self, query: str, *, llm: ChatOpenAI | None = None
    ) -> Result[dict, Error]:
        llm = llm or self._get_llm(profile_name="fast_lite")
        prompt = ChatPromptTemplate.from_messages([("user", INTENT_CLASSIFIER_PROMPT)])

        try:
            current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            chain = prompt | llm
            response = await chain.ainvoke(
                {"query": query, "current_time": current_time}
            )
            await self._track_usage(response, purpose="intent_classifier")
            content = response.content.strip()

            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]

            parsed = json.loads(content.strip())
            return Return.ok(parsed)

        except Exception as e:
            logger.error(f"Intent classification failed: {e}")
            return Return.err(Error(code="classify_error", message=str(e)))

    async def _overview(
        self,
        query: str,
        context: str,
        language: str,
        *,
        llm: ChatOpenAI | None = None,
    ) -> Result[str, Error]:
        llm = llm or self._get_llm()
        prompt = ChatPromptTemplate.from_messages(
            [("system", OVERVIEW_SYSTEM_PROMPT), ("user", OVERVIEW_USER_PROMPT)]
        )

        try:
            chain = prompt | llm
            response = await chain.ainvoke(
                {
                    "language": language,
                    "context": context or "Không có ngữ cảnh.",
                    "query": query,
                }
            )
            await self._track_usage(response, purpose="overview")
            return Return.ok(response.content)
        except Exception as e:
            logger.error(f"Overview generation failed: {e}")
            return Return.err(Error(code="overview_error", message=str(e)))

    async def _answer(
        self,
        query: str,
        context: Optional[str | list[dict]],
        language: str,
        *,
        llm: ChatOpenAI | None = None,
    ) -> Result[str, Error]:
        llm = llm or self._get_llm()
        current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if isinstance(context, list):
            full_prompt = build_enhanced_prompt(
                query=query,
                items=context,
                project_name="EnlesWiki",
                current_time=current_time,
            )
        else:
            full_prompt = build_simple_prompt(
                query,
                context or "",
                current_time=current_time,
            )

        try:
            response = await llm.ainvoke(full_prompt)
            await self._track_usage(response, purpose="answer")
            return Return.ok(response.content)
        except Exception as e:
            logger.error(f"Answer generation failed: {e}")
            return Return.err(Error(code="answer_error", message=str(e)))

    async def generate_batch(
        self,
        batch_facts: list[ChunkFacts],
        batch_code: list[str],
        batch_docstrings: list[str],
        *,
        llm: ChatOpenAI | None = None,
    ) -> Result[list[tuple[str, SemanticMetadata]], Error]:
        if not batch_facts:
            return Return.ok([("", SemanticMetadata()) for _ in batch_facts])

        llm = llm or self._get_llm()

        items_str = ""
        for i, (facts, code, doc) in enumerate(
            zip(batch_facts, batch_code, batch_docstrings)
        ):
            items_str += f"\n--- ITEM {i} ---\n"
            items_str += f"FILE: {facts.file_path}\n"
            items_str += f"NAME: {facts.name} ({facts.chunk_type})\n"
            parent = facts.parent_context or "module-level"
            items_str += f"PARENT: {parent}\n"
            imports_preview = ", ".join(facts.imports[:10])
            items_str += f"IMPORTS: {imports_preview}\n"
            items_str += f"PARAMETERS: {facts.parameters}\n"
            items_str += f"RETURNS: {facts.return_type}\n"
            if doc:
                items_str += f"EXISTING_DOCSTRING:\n{doc}\n"
            items_str += f"CODE:\n{code[:3000]}\n"

        full_prompt = METADATA_SYSTEM_PROMPT.format(
            count=len(batch_facts), items_str=items_str
        )

        from tenacity import retry, wait_exponential, stop_after_attempt
        import httpx

        # Wrap the LLM call with Tenacity for exponential backoff on rate limits
        @retry(
            wait=wait_exponential(multiplier=1, min=2, max=30),
            stop=stop_after_attempt(5),
            reraise=True,
        )
        async def _call_llm_with_retry():
            return await llm.ainvoke(full_prompt)

        try:
            response = await _call_llm_with_retry()
            await self._track_usage(response, purpose="metadata")
            content = (
                response.content if hasattr(response, "content") else str(response)
            )

            results = self._parse_batch_response(content, len(batch_facts))
            return Return.ok(results)

        except Exception as e:
            logger.error(f"Batch generation failed after retries: {e}")
            return Return.err(Error(message=str(e), code="llm_error"))

    @staticmethod
    def _parse_batch_response(
        content: str, batch_size: int
    ) -> list[tuple[str, SemanticMetadata]]:
        import re

        if not content or not content.strip():
            return [("", SemanticMetadata()) for _ in range(batch_size)]

        pattern = re.compile(
            r"---\s*ITEM\s*(\d+)\s*---(.*?)(?=---\s*ITEM\s*\d+\s*---|$)",
            re.DOTALL,
        )

        parsed_map = {}
        for match in pattern.finditer(content):
            idx_str = match.group(1).strip()
            block = match.group(2)
            try:
                idx = int(idx_str)
            except ValueError:
                continue

            data = {
                "summary": "",
                "purpose": "",
                "domain": "unknown",
                "layer": "unknown",
                "responsibilities": [],
                "dependencies": [],
                "side_effects": [],
                "related_flows": [],
                "confidence": 0.0,
                "docstring": "",
            }

            for line in block.strip().split("\n"):
                if ":" not in line:
                    continue
                key, val = line.split(":", 1)
                key = key.strip().upper()
                val = val.strip()

                if key == "SUMMARY":
                    data["summary"] = val
                elif key == "PURPOSE":
                    data["purpose"] = val
                elif key == "DOMAIN":
                    data["domain"] = val
                elif key == "LAYER":
                    data["layer"] = val
                elif key == "CONFIDENCE":
                    try:
                        data["confidence"] = float(val) if val else 0.0
                    except ValueError:
                        data["confidence"] = 0.0
                elif key == "DOCSTRING":
                    data["docstring"] = val
                elif key == "RESPONSIBILITIES":
                    data["responsibilities"] = [
                        x.strip() for x in val.split(",") if x.strip()
                    ]
                elif key == "DEPENDENCIES":
                    data["dependencies"] = [
                        x.strip() for x in val.split(",") if x.strip()
                    ]
                elif key == "SIDE_EFFECTS":
                    data["side_effects"] = [
                        x.strip() for x in val.split(",") if x.strip()
                    ]
                elif key == "RELATED_FLOWS":
                    data["related_flows"] = [
                        x.strip() for x in val.split(",") if x.strip()
                    ]

            parsed_map[idx] = data

        results = []
        for i in range(batch_size):
            if i in parsed_map:
                d = parsed_map[i]
                meta = SemanticMetadata(
                    summary=d["summary"],
                    purpose=d["purpose"],
                    domain=d["domain"],
                    layer=d["layer"],
                    responsibilities=d["responsibilities"],
                    dependencies=d["dependencies"],
                    side_effects=d["side_effects"],
                    related_flows=d["related_flows"],
                    confidence=d["confidence"],
                )
                results.append((d["docstring"], meta))
            else:
                results.append(("", SemanticMetadata()))

        return results
