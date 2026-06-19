from abc import ABC, abstractmethod


class UnitOfWork(ABC):
    user_repository = None
    user_github_repository = None
    repo_repository = None
    ingestion_job_repository = None
    github_repo_repository = None
    chat_history_repository = None
    session_graph_repository = None
    feedback_repository = None
    correction_repository = None
    llm_usage_repository = None
    notification_repository = None
    system_event_repository = None
    audit_log_repository = None
    admin_setting_repository = None

    @abstractmethod
    async def __aenter__(self):
        pass

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

    @abstractmethod
    def commit(self):
        pass

    @abstractmethod
    def rollback(self):
        pass
