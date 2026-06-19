from collections.abc import Callable

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorClientSession
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from src.adapters.repositories.github_repo_repository import GithubRepoRepository
from src.adapters.repositories.ingestion_job_repository import IngestionJobRepository
from src.adapters.repositories.llm_usage_repository import LLMUsageRepository
from src.adapters.repositories.mongo_chat_history_repository import (
    MongoChatHistoryRepository,
)
from src.adapters.repositories.mongo_session_graph_repository import (
    MongoSessionGraphRepository,
)
from src.adapters.repositories.mongo_feedback_repository import MongoFeedbackRepository
from src.adapters.repositories.mongo_correction_repository import (
    MongoCorrectionRepository,
)
from src.adapters.repositories.repo_repository import RepoRepository
from src.adapters.repositories.notification_repository import NotificationRepository
from src.adapters.repositories.system_event_repository import SystemEventRepository
from src.adapters.repositories.audit_log_repository import SQLAuditLogRepository
from src.adapters.repositories.admin_setting_repository import SQLAdminSettingRepository
from src.adapters.repositories.user_repository import UserRepository
from src.adapters.repositories.user_github_repository import UserGithubRepository
from src.app.services.unit_of_work import UnitOfWork


class SQLAlchemyUnitOfWork(UnitOfWork):
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        mongo_client_factory: Callable[[], AsyncIOMotorClient],
        mongo_db_name: str,
    ):
        self.session_factory = session_factory
        self.mongo_client_factory = mongo_client_factory
        self.mongo_db_name = mongo_db_name
        self.session: AsyncSession | None = None
        self.mongo_client: AsyncIOMotorClient | None = None
        self.user_repository: UserRepository | None = None
        self.user_github_repository: UserGithubRepository | None = None
        self.repo_repository: RepoRepository | None = None
        self.ingestion_job_repository: IngestionJobRepository | None = None
        self.github_repo_repository: GithubRepoRepository | None = None
        self.chat_history_repository: MongoChatHistoryRepository | None = None
        self.session_graph_repository: MongoSessionGraphRepository | None = None
        self.feedback_repository: MongoFeedbackRepository | None = None
        self.correction_repository: MongoCorrectionRepository | None = None
        self.llm_usage_repository: LLMUsageRepository | None = None
        self.notification_repository: NotificationRepository | None = None
        self.system_event_repository: SystemEventRepository | None = None
        self.audit_log_repository: SQLAuditLogRepository | None = None
        self.admin_setting_repository: SQLAdminSettingRepository | None = None

    async def __aenter__(self):
        self.session = self.session_factory()
        self.mongo_client = self.mongo_client_factory()

        mongo_db = self.mongo_client[self.mongo_db_name]

        self.user_repository = UserRepository(self.session)
        self.user_github_repository = UserGithubRepository(self.session)
        self.repo_repository = RepoRepository(self.session)
        self.ingestion_job_repository = IngestionJobRepository(self.session)
        self.github_repo_repository = GithubRepoRepository(self.session)
        self.chat_history_repository = MongoChatHistoryRepository(mongo_db)
        self.session_graph_repository = MongoSessionGraphRepository(mongo_db)
        self.feedback_repository = MongoFeedbackRepository(mongo_db)
        self.correction_repository = MongoCorrectionRepository(mongo_db)
        self.llm_usage_repository = LLMUsageRepository(self.session)
        self.notification_repository = NotificationRepository(self.session)
        self.system_event_repository = SystemEventRepository(self.session)
        self.audit_log_repository = SQLAuditLogRepository(self.session)
        self.admin_setting_repository = SQLAdminSettingRepository(self.session)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type:
                await self.rollback()
            else:
                await self.commit()
        finally:
            if self.session:
                await self.session.close()
            self.session = None
            self.mongo_client = None
            self.user_repository = None
            self.user_github_repository = None
            self.repo_repository = None
            self.ingestion_job_repository = None
            self.github_repo_repository = None
            self.chat_feedback_repository = None
            self.chat_history_repository = None
            self.session_graph_repository = None
            self.feedback_repository = None
            self.correction_repository = None
            self.llm_usage_repository = None
            self.notification_repository = None
            self.system_event_repository = None
            self.audit_log_repository = None
            self.admin_setting_repository = None

    async def commit(self):
        if self.session:
            await self.session.commit()

    async def rollback(self):
        if self.session:
            await self.session.rollback()
