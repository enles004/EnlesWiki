import logging
from typing import Any, Optional

from libs.result import Result, Return, Error, Err
from src.adapters.services.workers.celery.celery_worker import worker
from src.adapters.services.workers.celery.task_names import ingest_repo
from src.app.enles_wiki.agents.orchestrator import Orchestrator
from src.app.enles_wiki.agents.orchestrator_state import OrchestratorState
from src.domain.models import SearchResult
from src.domain.retrieval_plan import QueryMode

logger = logging.getLogger(__name__)


class CeleryOrchestrator(Orchestrator):
    def __init__(self, orchestrator_agent: Any):
        self._orchestrator_agent = orchestrator_agent

    async def index_project(
        self,
        repo: Any,
        job: Any,
        github_token: str,
        incremental: bool = False,
        new_commit_hash: str | None = None,
    ) -> Result[dict, Error]:
        logger.info(
            f"Triggering Celery ingestion task for project {repo.id} (incremental={incremental})"
        )

        try:
            repo_dict = repo.model_dump(mode="json")
            logger.info(
                f"[CeleryOrchestrator] Sending task {ingest_repo} to queue 'ingestion_queue'"
            )

            worker.send_task(
                ingest_repo,
                args=[repo_dict, github_token, incremental, new_commit_hash],
                queue="ingestion_queue",
            )

            return Return.ok({"correlation_id": str(repo.id)})

        except Exception as e:
            logger.error(f"Failed to trigger Celery task: {e}")
            return Err(Error(message=str(e), code="celery_trigger_failed"))

    async def clean_up(self) -> Result[None, Error]:
        return Return.ok(None)
