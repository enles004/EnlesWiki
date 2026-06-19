import os
from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field


class EmbeddingConfig(BaseModel):
    provider: str = Field(default="openai")
    model: str = Field(default="text-embedding-3-small")
    api_key: str | None = Field(default=None)
    api_base: str | None = Field(default=None)
    dimension: int = Field(default=1536)
    batch_size: int = Field(default=100)


class Neo4jConfig(BaseModel):
    uri: str = Field(default="bolt://localhost:7687")
    username: str = Field(default="neo4j")
    password: str = Field(default="password")
    database: str = Field(default="neo4j")


class QdrantConfig(BaseModel):
    host: str = Field(default="localhost")
    port: int = Field(default=6333)
    api_key: Optional[str] = Field(default=None)
    collection_prefix: str = Field(default="code_")
    vector_dimension: int = Field(default=1536)


class TreeSitterConfig(BaseModel):
    pyright_path: str = Field(default="pyright-langserver")
    gopls_path: str = Field(default="gopls")
    typescript_language_server_path: str = Field(default="typescript-language-server")


class IndexingConfig(BaseModel):
    supported_languages: list[str] = Field(
        default=["python", "javascript", "typescript", "java", "go", "csharp", "rust"]
    )
    max_file_size_kb: int = Field(default=10240)  # 10MB (increased from 1MB)
    chunk_size: int = Field(default=2000)
    include_comments: bool = Field(default=True)
    incremental_indexing: bool = Field(default=True)  # Default: True
    batch_size: int = Field(default=50)  # Increased from 20
    incremental_threshold: int = Field(default=100)  # Fallback to full if > 100 files
    always_llm_for: list[str] = Field(
        default=["export", "public", "api", "create", "update", "delete"]
    )
    metadata_threshold: float = Field(default=0.6)  # Rule-based confidence threshold


class ModelProfile(BaseModel):
    model: str = "gpt-4o"
    temperature: float = 0.3
    max_tokens: int = 500
    max_context_window: int = 16000
    api_base: Optional[str] = Field(default=None)
    api_key: Optional[str] = Field(default=None)


class ModelPricing(BaseModel):
    prompt_price_per_1k: float = Field(default=0.0, description="Giá trên 1000 token prompt (USD)")
    completion_price_per_1k: float = Field(default=0.0, description="Giá trên 1000 token completion (USD)")


class LLMConfig(BaseModel):
    api_key: Optional[str] = Field(default=None)
    api_base: Optional[str] = Field(default=None)
    model: str = Field(default="gpt-4o-mini")
    temperature: float = Field(default=0.3)
    max_tokens: int = Field(default=500)
    max_context_window: int = Field(default=16000)
    enable_doc_generation: bool = Field(default=True)
    batch_size: int = Field(default=25)
    profiles: dict[str, "ModelProfile"] = Field(default_factory=dict)
    pricing: dict[str, ModelPricing] = Field(default_factory=lambda: {
        "gpt-4o": ModelPricing(prompt_price_per_1k=0.01, completion_price_per_1k=0.03),
        "gpt-4o-mini": ModelPricing(prompt_price_per_1k=0.0015, completion_price_per_1k=0.006),
        "text-embedding-3-small": ModelPricing(prompt_price_per_1k=0.00002, completion_price_per_1k=0.0),
        "text-embedding-3-large": ModelPricing(prompt_price_per_1k=0.00013, completion_price_per_1k=0.0),
        "deepseek-chat": ModelPricing(prompt_price_per_1k=0.00027, completion_price_per_1k=0.0011),
        "deepseek-reasoner": ModelPricing(prompt_price_per_1k=0.00055, completion_price_per_1k=0.00219),
        # Models actually used by env.yaml llm_prod profiles. Rates mirror the
        # deepseek-chat/-reasoner tiers — verify against the DeepSeek price page.
        "deepseek-v4-flash": ModelPricing(prompt_price_per_1k=0.00027, completion_price_per_1k=0.0011),
        "deepseek-v4-pro": ModelPricing(prompt_price_per_1k=0.00055, completion_price_per_1k=0.00219),
    })

    def get_profile(self, mode_name: str) -> "ModelProfile":
        if self.profiles and mode_name in self.profiles:
            return self.profiles[mode_name]
        return ModelProfile(
            model=self.model,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            max_context_window=self.max_context_window,
            api_base=self.api_base,
            api_key=self.api_key,
        )

    def estimate_cost(self, model: str, prompt_tokens: int, completion_tokens: int) -> float:
        """Estimate cost in USD for an LLM call based on token counts."""
        p = self.pricing.get(model)
        if p is None:
            # Providers often return dated/versioned ids (deepseek-v4-flash-20260115);
            # fall back to the longest pricing entry the id starts with.
            prefixes = [name for name in self.pricing if model.startswith(name)]
            p = self.pricing[max(prefixes, key=len)] if prefixes else ModelPricing()
        return (prompt_tokens / 1000 * p.prompt_price_per_1k) + (completion_tokens / 1000 * p.completion_price_per_1k)


class RetrievalConfig(BaseModel):
    semantic_weight: float = Field(default=0.7)  # 70%
    structural_weight: float = Field(default=0.3)  # 30% (BM25)
    rrf_k: int = Field(default=60)
    enable_reranking: bool = Field(default=False)
    enable_bm25: bool = Field(default=True)  # Enable BM25 hybrid
    min_query_length: int = Field(default=2)  # Minimum chars for search
    use_rrf: bool = Field(default=True)  # Use RRF instead of weighted merge
    mmr_lambda: float = Field(default=0.7)  # MMR relevance/diversity trade-off
    use_mmr: bool = Field(default=True)  # Enable MMR diversification
    enable_evaluation: bool = Field(default=False)  # Log retrieval metrics


class ZoeConfig(BaseModel):
    serper_api_key: str = Field(default="")
    firecrawl_api_key: str = Field(default="")
    cache_ttl: int = Field(default=86400)
    rate_limit_per_user: int = Field(default=20)


class MongoConfig(BaseModel):
    uri: str = Field(default="mongodb://localhost:27017")
    database: str = Field(default="chat_history")


class DatabaseConfig(BaseModel):
    db_uri: str
    migration_db_uri: str


class APIConfig(BaseModel):
    prefix: str = Field(default="/api")
    port: int = Field(default=8000)
    host: str = Field(default="0.0.0.0")
    cors_origins: list[str]


class AuthConfig(BaseModel):
    disabled: bool = Field(default=False)
    jwt_secret_key: str
    jwt_algorithm: str = Field(default="HS256")
    jwt_access_token_expire_minutes: int = Field(default=30)
    reset_password_base_url: str = Field(default="")


class RedisConfig(BaseModel):
    url: str


class TelegramConfig(BaseModel):
    bot_token: str = Field(default="")
    chat_id: str = Field(default="")


class SMTPConfig(BaseModel):
    server: str
    port: int
    username: str | None = None
    password: str | None = None
    from_mail: str | None = None
    use_tls: bool = Field(default=True)
    domain: str


class GitHubConfig(BaseModel):
    api_base_url: str
    timeout: int = Field(default=30)
    client_id: str = Field(default="")
    client_secret: str = Field(default="")
    redirect_uri: str = Field(default="")


class CeleryConfig(BaseModel):
    broker_url: str
    task_queue: str = Field(default="high_priority")
    concurrency: int = Field(default=1)


def _parse_llm_profiles(llm_section: dict) -> dict[str, ModelProfile]:
    profiles_raw = llm_section.get("profiles", {})
    profiles = {}
    default_model = llm_section.get("model", "gpt-4o-mini")
    default_api_base = llm_section.get("api_base")
    default_api_key = llm_section.get("api_key")
    for name, pdata in profiles_raw.items():
        profiles[name] = ModelProfile(
            model=pdata.get("model", default_model),
            temperature=float(pdata.get("temperature", 0.3)),
            max_tokens=int(pdata.get("max_tokens", 500)),
            max_context_window=int(pdata.get("max_context_window", 16000)),
            api_base=pdata.get("api_base") or default_api_base,
            api_key=pdata.get("api_key") or default_api_key,
        )
    return profiles


class ApplicationConfig(BaseModel):
    environment: str = Field(default="dev")
    repo_storage_path: str
    log_level: str = Field(default="INFO")
    enable_logging_middleware: bool = Field(default=True)

    database: DatabaseConfig
    api: APIConfig
    auth: AuthConfig
    redis: RedisConfig
    telegram: TelegramConfig
    smtp: SMTPConfig
    github: GitHubConfig
    celery: CeleryConfig
    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    neo4j: Neo4jConfig = Field(default_factory=Neo4jConfig)
    qdrant: QdrantConfig = Field(default_factory=QdrantConfig)
    tree_sitter: TreeSitterConfig = Field(default_factory=TreeSitterConfig)
    indexing: IndexingConfig = Field(default_factory=IndexingConfig)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    zoe: ZoeConfig = Field(default_factory=ZoeConfig)
    mongo: MongoConfig = Field(default_factory=MongoConfig)

    @staticmethod
    def _resolve_path(path: str, root: str) -> str:
        if os.path.isabs(path):
            return path
        return os.path.normpath(os.path.join(root, path))

    @classmethod
    def from_yaml(cls, path: Path) -> "ApplicationConfig":
        load_dotenv()  # Load .env file if present

        with open(path, "r") as f:
            data = yaml.safe_load(f) or {}

        root_path = os.path.dirname(path)

        default_section = data.get("default", {})
        api_section = data.get("api", {})
        database_section = data.get("database", {})
        redis_section = data.get("redis", {})
        auth_section = data.get("auth", {})
        smtp_section = data.get("smtp", {})
        celery_section = data.get("celery", {})
        github_section = data.get("github", {})
        neo4j_section = data.get("neo4j", {})
        qdrant_section = data.get("qdrant", {})
        embedding_section = data.get("embedding", {})
        # Resolve environment and dynamically select LLM section (prod vs dev/test)
        env_mode = os.environ.get("ENVIRONMENT") or default_section.get("environment", "dev")
        if env_mode == "prod":
            llm_section = data.get("llm_prod", data.get("llm", {}))
        else:
            llm_section = data.get("llm_test", data.get("llm", {}))
        mongo_section = data.get("mongo", {})
        zoe_section = data.get("zoe", {})

        # Resolve embedding config with env var overrides
        emb_provider = (
            os.environ.get("EMBEDDING_PROVIDER")
            or embedding_section.get("provider", "openai")
        )
        emb_model = (
            os.environ.get("EMBEDDING_MODEL")
            or embedding_section.get("model", "text-embedding-3-small")
        )
        emb_key = (
            os.environ.get("EMBEDDING_API_KEY")
            or embedding_section.get("api_key")
            or os.environ.get("OPENAI_API_KEY")
        )
        emb_base = (
            os.environ.get("EMBEDDING_API_BASE")
            or embedding_section.get("api_base")
            or os.environ.get("OPENAI_API_BASE")
        )

        # Resolve LLM config with env var overrides
        llm_model = (
            os.environ.get("LLM_MODEL")
            or llm_section.get("model", "gpt-4o-mini")
        )
        llm_key = (
            os.environ.get("LLM_API_KEY")
            or llm_section.get("api_key")
            or os.environ.get("OPENAI_API_KEY")
        )
        llm_base = (
            os.environ.get("LLM_API_BASE")
            or llm_section.get("api_base")
            or os.environ.get("OPENAI_API_BASE")
        )

        # CORS origins
        cors_raw = api_section.get("cors_origins", "http://localhost:3000")
        cors_origins = cors_raw if isinstance(cors_raw, list) else [cors_raw]

        return cls(
            environment=default_section.get("environment", "dev"),
            repo_storage_path=cls._resolve_path(
                default_section.get(
                    "repo_storage_path",
                    os.path.join(root_path, "data", "repos"),
                ),
                root_path,
            ),
            log_level=default_section.get("log_level", "INFO"),
            enable_logging_middleware=bool(
                default_section.get("enable_logging_middleware", True)
            ),
            database=DatabaseConfig(
                db_uri=database_section["db_uri"],
                migration_db_uri=database_section["migration_db_uri"],
            ),
            api=APIConfig(
                prefix=api_section.get("prefix", "/api"),
                port=api_section.get("port", 8000),
                host=api_section.get("host", "0.0.0.0"),
                cors_origins=cors_origins,
            ),
            auth=AuthConfig(
                disabled=bool(auth_section.get("disabled", False)),
                jwt_secret_key=auth_section["jwt_secret_key"],
                jwt_algorithm=auth_section.get("jwt_algorithm", "HS256"),
                jwt_access_token_expire_minutes=int(
                    auth_section.get("jwt_access_token_expire_minutes", 30)
                ),
                reset_password_base_url=auth_section.get(
                    "reset_password_base_url", ""
                ),
            ),
            redis=RedisConfig(url=redis_section["url"]),
            telegram=TelegramConfig(
                bot_token=data.get("TELEGRAM_BOT_TOKEN", ""),
                chat_id=data.get("TELEGRAM_CHAT_ID", ""),
            ),
            smtp=SMTPConfig(
                server=smtp_section["server"],
                port=smtp_section["port"],
                username=smtp_section.get("username"),
                password=smtp_section.get("password"),
                from_mail=smtp_section.get("from_mail"),
                use_tls=smtp_section.get("use_tls", True),
                domain=smtp_section["domain"],
            ),
            github=GitHubConfig(
                api_base_url=github_section["api_base_url"],
                client_id=github_section.get("client_id", ""),
                client_secret=github_section.get("client_secret", ""),
                redirect_uri=github_section.get("redirect_uri", ""),
            ),
            celery=CeleryConfig(
                broker_url=celery_section["broker_url"],
                task_queue=celery_section.get("task_queue", "high_priority"),
                concurrency=celery_section.get("concurrency", 1),
            ),
            embedding=EmbeddingConfig(
                provider=emb_provider,
                model=emb_model,
                api_key=emb_key,
                api_base=emb_base,
            ),
            llm=LLMConfig(
                api_key=llm_key,
                api_base=llm_base,
                model=llm_model,
                temperature=float(llm_section.get("temperature", 0.3)),
                max_tokens=int(llm_section.get("max_tokens", 500)),
                profiles=_parse_llm_profiles(llm_section),
            ),
            neo4j=Neo4jConfig(
                uri=neo4j_section["uri"],
                username=neo4j_section["username"],
                password=neo4j_section["password"],
                database=neo4j_section["database"],
            ),
            qdrant=QdrantConfig(
                host=qdrant_section["host"],
                port=int(qdrant_section["port"]),
                api_key=qdrant_section.get("api_key"),
                collection_prefix=qdrant_section.get(
                    "collection_prefix", "code_"
                ),
                vector_dimension=int(
                    qdrant_section.get("vector_dimension", 1536)
                ),
            ),
            retrieval=RetrievalConfig(
                semantic_weight=float(
                    data.get("RETRIEVAL_SEMANTIC_WEIGHT", 0.5)
                ),
                structural_weight=float(
                    data.get("RETRIEVAL_STRUCTURAL_WEIGHT", 0.5)
                ),
                rrf_k=int(data.get("RETRIEVAL_RRF_K", 60)),
                enable_reranking=bool(
                    data.get("RETRIEVAL_ENABLE_RERANKING", False)
                ),
            ),
            mongo=MongoConfig(
                uri=mongo_section.get("uri", "mongodb://localhost:27017"),
                database=mongo_section.get("database", "chat_history"),
            ),
            zoe=ZoeConfig(
                serper_api_key=zoe_section.get("serper_api_key") or os.environ.get("ZOE_SERPER_API_KEY", ""),
                firecrawl_api_key=zoe_section.get("firecrawl_api_key") or os.environ.get("ZOE_FIRECRAWL_API_KEY", ""),
                cache_ttl=int(zoe_section.get("cache_ttl", 86400)),
                rate_limit_per_user=int(zoe_section.get("rate_limit_per_user", 20)),
            ),
        )

    @classmethod
    def from_env(cls) -> "ApplicationConfig":
        config_path = Path(os.path.dirname(__file__)) / "env.yaml"
        if config_path.exists():
            return cls.from_yaml(config_path)
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    def to_yaml(self, path: Path) -> None:
        with open(path, "w") as f:
            yaml.dump(self.model_dump(), f, default_flow_style=False)


_config: Optional[ApplicationConfig] = None


def get_config_main() -> ApplicationConfig:
    global _config
    if _config is None:
        _config = ApplicationConfig.from_env()
    return _config


def set_config(config: ApplicationConfig) -> None:
    global _config
    _config = config
