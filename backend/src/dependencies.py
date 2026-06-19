from typing import Optional

from config import get_config_main, ApplicationConfig
from src.adapters.services.auth_service import AuthService
from src.adapters.enles_wiki.celery_orchestrator import CeleryOrchestrator
from src.adapters.enles_wiki.embedding.openai_provider import OpenAIProvider
from src.adapters.enles_wiki.llm.enles_generator import EnlesGenerator
from src.adapters.enles_wiki.retrieval.hybrid_retriever import HybridRetriever
from src.app.use_cases.repos.index_repo import IndexRepoUseCase
from src.app.use_cases.repos.get_repo_internal import GetRepoInternalUseCase
from src.adapters.services.github_service import GitHubService
from src.adapters.enles_wiki.services.graph_traversal_service import (
    Neo4jGraphTraversalService,
)
from src.adapters.services.http_client import HTTPClient
from src.app.enles_wiki.services.ingestion_progress_service import (
    StandardIngestionProgressService,
)
from src.adapters.services.local_file_scanner import LocalFileScanner
from src.adapters.services.mail_service import SMTPMailService
from src.adapters.enles_wiki.services.memory_service import MongoMemoryService
from src.adapters.services.redis_service import RedisService
from src.adapters.repositories.mongo_chat_history_repository import (
    MongoChatHistoryRepository,
)
from src.adapters.repositories.mongo_feedback_repository import MongoFeedbackRepository
from src.adapters.repositories.mongo_correction_repository import (
    MongoCorrectionRepository,
)
from src.app.enles_wiki.services.feedback_evaluator import FeedbackEvaluator
from src.adapters.enles_wiki.services.feedback_evaluator.llm_feedback_evaluator import (
    LLMFeedbackEvaluator,
)
from src.app.enles_wiki.services.correction_bank import CorrectionBank
from src.adapters.enles_wiki.services.correction_bank.correction_bank_service import (
    CorrectionBankService,
)
from src.adapters.repositories.mongo_session_graph_repository import (
    MongoSessionGraphRepository,
)
from src.adapters.repositories.mongo_wiki_doc_repository import (
    MongoWikiDocRepository,
)
from src.adapters.repositories.mongo_wiki_doc_version_repository import (
    MongoWikiDocVersionRepository,
)
from src.adapters.repositories.sql_unit_of_work import SQLAlchemyUnitOfWork
from src.adapters.enles_wiki.tools.neo4j_code_search import Neo4jCodeSearchTool
from src.adapters.enles_wiki.tools.standard_project_analysis import (
    StandardProjectAnalysisTool,
)
from src.adapters.enles_wiki.tools.celery_index_trigger import CeleryIndexTriggerTool
from src.adapters.enles_wiki.tools.standard_retrieval import StandardCodeRetrievalTool
from src.adapters.enles_wiki.services.entity_extractor import EntityExtractor
from src.app.enles_wiki.tools.code_search import CodeSearchTool
from src.app.enles_wiki.tools.project_analysis import ProjectAnalysisTool
from src.app.enles_wiki.tools.index_trigger import IndexTriggerTool
from src.app.enles_wiki.tools.retrieval import CodeRetrievalTool
from src.app.enles_wiki.services.retrieval_planner import RetrievalPlanner
from src.app.enles_wiki.services.iterative_retriever import IterativeRetriever
from src.app.enles_wiki.services.ragas_evaluator import RAGASEvaluator
from src.adapters.enles_wiki.services.retrieval_planner.llm_planner import (
    LLMRetrievalPlanner,
)
from src.adapters.enles_wiki.services.retrieval_planner.prompts import (
    FAST_PLANNER_PROMPT,
    THINKING_PLANNER_PROMPT,
)
from src.adapters.enles_wiki.services.iterative_retriever.standard_iterative_retriever import (
    StandardIterativeRetriever,
)
from src.adapters.enles_wiki.services.ragas_evaluator.ragas_retrieval_evaluator import (
    RAGASRetrievalEvaluator,
)
from src.adapters.enles_wiki.retrieval.retrieval_evaluator import (
    RetrievalEvaluator,
)
from src.adapters.enles_wiki.services.reranker import SimpleReRanker
from src.adapters.services.context_window_manager import DefaultContextWindowManager
from src.adapters.enles_wiki.agents.team.zed import ZedRetriever
from src.adapters.enles_wiki.agents.team.gnar import GnarGraphAnalyst
from src.adapters.enles_wiki.agents.team.sett import SettCodeReviewer
from src.adapters.enles_wiki.agents.team.shen import ShenFactChecker
from src.adapters.enles_wiki.agents.team.hwei import HweiDiagramIllustrator
from src.adapters.enles_wiki.services.excalidraw_mcp_client import ExcalidrawMCPClient
from src.adapters.enles_wiki.agents.team.tris import TrisDocEnricher
from src.adapters.enles_wiki.agents.team.faris import FarisLeader
from src.adapters.enles_wiki.agents.team._base.skill_registry import SkillRegistry
from src.adapters.enles_wiki.agents.team.zoe import ZoeExternalSearcher
from src.adapters.enles_wiki.agents.team.zoe.tools import ZoeTools
from src.adapters.enles_wiki.search_providers.serper_search import SerperSearchProvider
from src.adapters.enles_wiki.search_providers.firecrawl_crawl import (
    FirecrawlCrawlProvider,
)
from src.adapters.services.http_client import HTTPClient
from pathlib import Path as _Path
from src.adapters.enles_wiki.agents.team.wiki_doc_leader import WikiDocLeader
from src.adapters.enles_wiki.agents.team.doc_writer import DocWriter
from src.adapters.enles_wiki.services.wiki_analyzer import WikiAnalyzer
from src.adapters.enles_wiki.services.content_hash_service import ContentHashService
from config import LLMConfig
from src.adapters.enles_wiki.services.manifest_parsers.registry import (
    StandardManifestParserRegistry,
)
from src.adapters.enles_wiki.services.manifest_parsers.package_json_parser import (
    PackageJsonParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.pyproject_toml_parser import (
    PyprojectTomlParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.requirements_txt_parser import (
    RequirementsTxtParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.go_mod_parser import GoModParser
from src.adapters.enles_wiki.services.manifest_parsers.cargo_toml_parser import (
    CargoTomlParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.pom_xml_parser import (
    PomXmlParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.csproj_parser import CsprojParser
from src.adapters.enles_wiki.services.manifest_parsers.pipfile_parser import (
    PipfileParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.setup_cfg_parser import (
    SetupCfgParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.gemfile_parser import (
    GemfileParser,
)
from src.adapters.enles_wiki.services.manifest_parsers.composer_json_parser import (
    ComposerJsonParser,
)
from src.adapters.enles_wiki.project_detector import ProjectDetector
from src.adapters.storage.mongo import get_mongo_client, get_mongo_db
from src.adapters.storage.neo4j import Neo4jStorage
from src.adapters.storage.postgres import create_session_factory
from src.adapters.storage.qdrant import QdrantStorage
from src.app.enles_wiki.agents.orchestrator import Orchestrator
from src.app.services.graph_traversal_service import GraphTraversalService
from src.app.services.ingestion_progress_service import IngestionProgressService
from src.app.services.memory_service import MemoryService
import asyncio
import weakref
from neo4j_agent_memory import MemoryClient, MemorySettings

_memory_client: MemoryClient | None = None


class _ProxyMemoryEmbedder:
    """Embedder for neo4j-agent-memory that reuses the project's OpenAIProvider.

    The library's built-in OpenAI embedder sends ``input`` as a bare string,
    which our local OpenAI-compatible embedding proxy rejects with HTTP 400
    (it only accepts an array). OpenAIProvider sends ``input=[text]`` (a list),
    so routing through it makes embeddings work against the same proxy the rest
    of the app already uses — no real OpenAI key required.
    """

    def __init__(self, provider, dimensions: int):
        self._provider = provider
        self._dimensions = dimensions

    @property
    def dimensions(self) -> int:
        return self._dimensions

    async def embed(self, text: str) -> list[float]:
        res = await self._provider.embed_query(text)
        if res.is_err():
            raise RuntimeError(str(res.err_value))
        return res.ok_value

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        res = await self._provider.embed_documents(texts)
        if res.is_err():
            raise RuntimeError(str(res.err_value))
        return res.ok_value


def get_neo4j_agent_memory_client() -> MemoryClient:
    global _memory_client
    if not _memory_client:
        import os
        from neo4j_agent_memory import LLMConfig as _MemLLMConfig

        cfg = get_config_main()

        # Entity extraction: we don't use spaCy/GLiNER (not installed) — extract
        # with the project's DeepSeek LLM instead. neo4j-agent-memory's OpenAI
        # client has no base_url field, so it reads OPENAI_BASE_URL/OPENAI_API_KEY
        # from the env. The embedder is a custom instance with its own explicit
        # base_url (the :4141 proxy), so it is unaffected by these.
        os.environ.setdefault("OPENAI_API_KEY", cfg.llm.api_key or "dummy")
        os.environ.setdefault("OPENAI_BASE_URL", cfg.llm.api_base)

        settings = MemorySettings(
            neo4j={
                "uri": cfg.neo4j.uri,
                "username": cfg.neo4j.username,
                "password": cfg.neo4j.password,
            },
            llm=_MemLLMConfig(
                provider="openai", model=cfg.llm.model, api_key=cfg.llm.api_key
            ),
            extraction={
                # Use the DeepSeek LLM as the sole extractor (no spaCy/GLiNER).
                "extractor_type": "llm",
                "enable_spacy": False,
                "enable_gliner": False,
                "enable_llm_fallback": True,
                "llm_model": cfg.llm.model,
            },
        )
        embedder = _ProxyMemoryEmbedder(
            OpenAIProvider(cfg.embedding), cfg.embedding.dimension
        )
        _memory_client = MemoryClient(settings, embedder=embedder)
    return _memory_client


config = get_config_main()

# Global session factory as fallback (primarily for API server startup or sync contexts)
_global_session_factory = create_session_factory(config.database.db_uri)
_loop_factories = weakref.WeakKeyDictionary()


def get_session_factory():
    try:
        loop = asyncio.get_running_loop()
        if loop not in _loop_factories:
            # Create a new factory and engine for this specific loop
            _loop_factories[loop] = create_session_factory(config.database.db_uri)
        return _loop_factories[loop]
    except RuntimeError:
        return _global_session_factory


# Avoid global instances for stateful services to prevent loop contamination in workers
# They are now initialized fresh in their respective get_* functions

# mail_service = SMTPMailService(...)

# auth_service = AuthService(...)
# openai_provider = OpenAIProvider(config.embedding)
file_scanner = LocalFileScanner()


def get_unit_of_work() -> SQLAlchemyUnitOfWork:
    return SQLAlchemyUnitOfWork(
        session_factory=get_session_factory(),
        mongo_client_factory=get_mongo_client,
        mongo_db_name=config.mongo.database,
    )


def get_repo_internal_uc() -> GetRepoInternalUseCase:
    """Build the internal repo lookup use case used by autonomous agents."""
    return GetRepoInternalUseCase(uow_factory=get_unit_of_work)


def get_chat_history_repository() -> MongoChatHistoryRepository:
    return MongoChatHistoryRepository(db=get_mongo_db())


def get_session_graph_repository() -> MongoSessionGraphRepository:
    return MongoSessionGraphRepository(db=get_mongo_db())


def get_wiki_doc_repository() -> MongoWikiDocRepository:
    return MongoWikiDocRepository(db=get_mongo_db())


def get_wiki_doc_version_repository() -> MongoWikiDocVersionRepository:
    return MongoWikiDocVersionRepository(db=get_mongo_db())


def get_content_hash_service() -> ContentHashService:
    return ContentHashService(
        neo4j_storage=get_neo4j_storage(),
        redis_service=get_redis_service(),
    )


def get_memory_service() -> MemoryService:
    return MongoMemoryService(
        chat_history_repo=get_chat_history_repository(),
        generator=get_enles_generator(),
        vector_storage=get_qdrant_storage(),
        embedding_provider=get_gemini_provider(),
        memory_client=get_neo4j_agent_memory_client(),
    )


def get_github_service() -> GitHubService:
    http_client = HTTPClient(
        base_url=config.github.api_base_url, timeout=config.github.timeout
    )
    return GitHubService(
        github_client=http_client,
        storage_path=config.repo_storage_path,
        oauth_client_id=config.github.client_id,
        oauth_client_secret=config.github.client_secret,
    )


_loop_redis = weakref.WeakKeyDictionary()


def get_redis_service() -> RedisService:
    try:
        loop = asyncio.get_running_loop()
        if loop not in _loop_redis:
            _loop_redis[loop] = RedisService(url=config.redis.url)
        return _loop_redis[loop]
    except RuntimeError:
        return RedisService(url=config.redis.url)


def get_gemini_provider() -> OpenAIProvider:
    return OpenAIProvider(config.embedding)


_loop_neo4j = weakref.WeakKeyDictionary()


def get_neo4j_storage() -> Neo4jStorage:
    try:
        loop = asyncio.get_running_loop()
        if loop not in _loop_neo4j:
            _loop_neo4j[loop] = Neo4jStorage(config=config.neo4j)
        return _loop_neo4j[loop]
    except RuntimeError:
        return Neo4jStorage(config=config.neo4j)


_loop_qdrant = weakref.WeakKeyDictionary()


def get_qdrant_storage() -> QdrantStorage:
    try:
        loop = asyncio.get_running_loop()
        if loop not in _loop_qdrant:
            _loop_qdrant[loop] = QdrantStorage(config=config.qdrant)
        return _loop_qdrant[loop]
    except RuntimeError:
        return QdrantStorage(config=config.qdrant)


def get_auth_service() -> AuthService:
    return AuthService(
        jwt_secret=config.auth.jwt_secret_key,
        jwt_algorithm=config.auth.jwt_algorithm,
        jwt_expiration_minutes=config.auth.jwt_access_token_expire_minutes,
    )


def get_hybrid_retriever() -> HybridRetriever:
    return HybridRetriever(
        embedding_provider=get_gemini_provider(),
        vector_storage=get_qdrant_storage(),
        graph_storage=get_neo4j_storage(),
        config=config.retrieval,
    )


_enles_generator: Optional[EnlesGenerator] = None


def get_enles_generator() -> EnlesGenerator:
    from src.adapters.enles_wiki.services.cost_tracker import SQLCostTracker

    return EnlesGenerator(
        setting=config.llm,
        cost_tracker=SQLCostTracker(config.llm, get_unit_of_work),
    )


def get_config() -> ApplicationConfig:
    return config


def get_graph_traversal_service() -> GraphTraversalService:
    return Neo4jGraphTraversalService(graph_storage=get_neo4j_storage())


def get_code_search_tool() -> CodeSearchTool:
    return Neo4jCodeSearchTool(
        graph_storage=get_neo4j_storage(), retriever=get_hybrid_retriever()
    )


def get_project_analysis_tool() -> ProjectAnalysisTool:
    return StandardProjectAnalysisTool(
        graph_storage=get_neo4j_storage(),
        generator=get_enles_generator(),
        graph_tool=get_graph_traversal_service(),
    )


def get_index_repo_use_case() -> IndexRepoUseCase:
    return IndexRepoUseCase(
        unit_of_work=get_unit_of_work(),
        orchest=get_orchestrator(),
        github_service=get_github_service(),
        redis_service=get_redis_service(),
        supported_languages=config.indexing.supported_languages,
    )


def get_index_trigger_tool() -> IndexTriggerTool:
    return CeleryIndexTriggerTool(use_case_factory=get_index_repo_use_case)


def get_retrieval_tool() -> CodeRetrievalTool:
    return StandardCodeRetrievalTool(retriever=get_hybrid_retriever())


def get_entity_extractor() -> EntityExtractor:
    return EntityExtractor(
        llm_config=config.llm,
        graph_storage=get_neo4j_storage(),
        code_search_tool=get_code_search_tool(),
    )


def _get_planner_config() -> LLMConfig:
    planner = config.llm.get_profile("planner")
    return LLMConfig(
        model=planner.model,
        api_key=planner.api_key,
        api_base=planner.api_base,
        temperature=planner.temperature,
        max_tokens=planner.max_tokens,
    )


def _get_planner_generator() -> EnlesGenerator:
    """Planner-profile generator with cost tracking attached.

    Untracked generators produce LLM calls invisible to the admin
    usage/cost dashboard — every generator must carry a tracker.
    """
    from src.adapters.enles_wiki.services.cost_tracker import SQLCostTracker

    planner_config = _get_planner_config()
    return EnlesGenerator(
        setting=planner_config,
        cost_tracker=SQLCostTracker(planner_config, get_unit_of_work),
    )


def get_retrieval_planner() -> RetrievalPlanner:
    return LLMRetrievalPlanner(
        generator=_get_planner_generator(),
        fast_prompt=FAST_PLANNER_PROMPT,
        thinking_prompt=THINKING_PLANNER_PROMPT,
    )


def _get_ragas_llm():
    from langchain_openai import ChatOpenAI
    from ragas.llms import LangchainLLMWrapper

    planner = config.llm.get_profile("planner")
    chat = ChatOpenAI(
        model=planner.model,
        temperature=planner.temperature,
        max_tokens=planner.max_tokens,
        api_key=planner.api_key,
        base_url=planner.api_base,
    )
    # DeepSeek rejects n>1 ("Invalid n value"); bypass_n makes ragas issue
    # n sequential single-completion calls (AnswerRelevancy uses n=3).
    return LangchainLLMWrapper(chat, bypass_n=True)


def _get_ragas_embeddings():
    from src.adapters.enles_wiki.llm.proxy_embeddings import ProxyEmbeddings

    return ProxyEmbeddings(config=config.embedding)


def get_ragas_evaluator() -> RAGASEvaluator:
    return RAGASRetrievalEvaluator(
        retrieval_evaluator=RetrievalEvaluator(),
        llm=_get_ragas_llm(),
        embeddings=_get_ragas_embeddings(),
    )


def get_iterative_retriever() -> IterativeRetriever:
    return StandardIterativeRetriever(
        hybrid_retriever=get_hybrid_retriever(),
        reranker=SimpleReRanker(),
        context_manager=DefaultContextWindowManager(),
        generator=_get_planner_generator(),
        ragas_evaluator=get_ragas_evaluator(),
    )


def get_orchestrator() -> Orchestrator:
    return CeleryOrchestrator(orchestrator_agent=None)


def get_progress_service() -> IngestionProgressService:
    return StandardIngestionProgressService(
        uow_factory=get_unit_of_work,
        redis_service=get_redis_service(),
    )


def get_file_scanner() -> LocalFileScanner:
    return file_scanner


def get_mail_service() -> SMTPMailService:
    return SMTPMailService(
        smtp_server=config.smtp.server,
        smtp_port=config.smtp.port,
        smtp_username=config.smtp.username,
        smtp_password=config.smtp.password,
        from_email=config.smtp.from_mail,
        use_tls=config.smtp.use_tls,
        reset_password_base_url=config.auth.reset_password_base_url,
        domain=config.smtp.domain,
    )


def get_skill_registry() -> SkillRegistry:
    """Load skill registry from agent team skill.md files."""
    skill_dir = _Path(__file__).parent / "adapters" / "enles_wiki" / "agents" / "team"
    return SkillRegistry(skill_dir)


def get_zoe_agent() -> ZoeExternalSearcher:
    config = get_config()
    zoe_config = config.zoe

    serper_http = HTTPClient(base_url="https://google.serper.dev", timeout=15)
    firecrawl_http = HTTPClient(base_url="https://api.firecrawl.dev", timeout=30)

    serper_provider = SerperSearchProvider(
        http_client=serper_http, api_key=zoe_config.serper_api_key
    )
    firecrawl_provider = FirecrawlCrawlProvider(
        http_client=firecrawl_http, api_key=zoe_config.firecrawl_api_key
    )

    tools = ZoeTools(
        search_primary=serper_provider,
        search_fallback=None,
        crawl_provider=firecrawl_provider,
        generator=get_enles_generator(),
        redis_service=get_redis_service(),
        cache_ttl=zoe_config.cache_ttl,
        rate_limit_per_user=zoe_config.rate_limit_per_user,
    )
    return ZoeExternalSearcher(tools=tools)


def get_faris_leader() -> FarisLeader:
    gen = get_enles_generator()
    registry = get_skill_registry()
    return FarisLeader(
        agents={
            "zed": ZedRetriever(
                retriever=get_hybrid_retriever(),
                iterative_retriever=get_iterative_retriever(),
                get_repo_uc=get_repo_internal_uc(),
            ),
            "shen": ShenFactChecker(generator=gen),
            "gnar": GnarGraphAnalyst(
                graph_traversal=Neo4jGraphTraversalService(get_neo4j_storage()),
                code_search=Neo4jCodeSearchTool(
                    graph_storage=get_neo4j_storage(),
                    retriever=get_hybrid_retriever(),
                ),
                generator=gen,
            ),
            "sett": SettCodeReviewer(generator=gen),
            "tris": TrisDocEnricher(
                vector_storage=get_qdrant_storage(),
                embedding_provider=get_gemini_provider(),
                generator=gen,
            ),
            "hwei": HweiDiagramIllustrator(
                generator=gen,
            ),
            "zoe": get_zoe_agent(),
        },
        skill_registry=registry,
        generator=gen,
        correction_bank=get_correction_bank(),
    )


def get_wiki_doc_leader() -> WikiDocLeader:
    gen = get_enles_generator()
    shen = ShenFactChecker(generator=gen)
    analyzer = WikiAnalyzer(generator=gen)
    return WikiDocLeader(
        gnar=GnarGraphAnalyst(
            graph_traversal=Neo4jGraphTraversalService(get_neo4j_storage()),
            code_search=Neo4jCodeSearchTool(
                graph_storage=get_neo4j_storage(),
                retriever=get_hybrid_retriever(),
            ),
            generator=gen,
        ),
        zed=ZedRetriever(
            retriever=get_hybrid_retriever(),
            get_repo_uc=get_repo_internal_uc(),
        ),
        doc_writer=DocWriter(generator=gen),
        generator=gen,
        shen=shen,
        analyzer=analyzer,
        zoe=get_zoe_agent(),
        graph_storage=get_neo4j_storage(),
    )


def get_manifest_parser_registry() -> StandardManifestParserRegistry:
    registry = StandardManifestParserRegistry()
    # Python
    registry.register(PyprojectTomlParser())
    registry.register(RequirementsTxtParser())  # also matches requirements-*.txt
    registry.register(PipfileParser())
    registry.register(SetupCfgParser())
    # JavaScript / TypeScript
    registry.register(PackageJsonParser())
    # JVM
    registry.register(GoModParser())
    registry.register(CargoTomlParser())
    registry.register(PomXmlParser())
    # .NET
    registry.register(CsprojParser())
    # Ruby
    registry.register(GemfileParser())
    # PHP
    registry.register(ComposerJsonParser())
    return registry


def get_project_detector() -> ProjectDetector:
    return ProjectDetector(registry=get_manifest_parser_registry())


def get_feedback_repository() -> MongoFeedbackRepository:
    return MongoFeedbackRepository(db=get_mongo_db())


def get_correction_repository() -> MongoCorrectionRepository:
    return MongoCorrectionRepository(db=get_mongo_db())


def get_feedback_evaluator() -> FeedbackEvaluator:
    from src.adapters.enles_wiki.services.feedback_evaluator.ragas_feedback_evaluator import (
        RAGASFeedbackEvaluator,
    )

    return RAGASFeedbackEvaluator(
        ragas_evaluator=get_ragas_evaluator(),
    )


def get_correction_bank() -> CorrectionBank:
    from src.adapters.enles_wiki.services.feedback_evaluator.llm_feedback_evaluator import (
        LLMFeedbackEvaluator,
    )

    # Corrections need an LLM generator; the RAGAS evaluator returned by
    # get_feedback_evaluator() only scores answers and cannot generate them.
    return CorrectionBankService(
        correction_repo=get_correction_repository(),
        embedding_provider=get_gemini_provider(),
        evaluator=LLMFeedbackEvaluator(generator=_get_planner_generator()),
    )


# Graph use cases are constructed directly inside their route handlers
# (pattern B — see src/api/routes/graph/). Route handlers are async, so
# get_neo4j_storage()/get_graph_traversal_service() resolve on the event loop.

from src.adapters.enles_wiki.services.citation_service import CitationService
from src.adapters.enles_wiki.services.citation_graph_service import CitationGraphService


def get_citation_service() -> CitationService:
    return CitationService(neo4j_storage=get_neo4j_storage())


def get_citation_graph_service() -> CitationGraphService:
    return CitationGraphService(neo4j_storage=get_neo4j_storage())


from src.adapters.services.rate_limiter import RedisRateLimiter
from src.app.enles_wiki.services.project_context_service import (
    ProjectContextService,
)


def get_project_context_service() -> ProjectContextService:
    return ProjectContextService(
        session_factory=get_session_factory(),
        wiki_doc_repo=get_wiki_doc_repository(),
        redis_service=get_redis_service(),
    )


def get_rate_limiter() -> RedisRateLimiter:
    return RedisRateLimiter(redis=get_redis_service())


async def get_audit_log_repository():
    from src.adapters.repositories.audit_log_repository import SQLAuditLogRepository

    async with get_session_factory()() as session:
        yield SQLAuditLogRepository(session)


async def get_admin_setting_repository():
    from src.adapters.repositories.admin_setting_repository import (
        SQLAdminSettingRepository,
    )

    async with get_session_factory()() as session:
        yield SQLAdminSettingRepository(session)
