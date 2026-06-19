import json
import logging
from dataclasses import dataclass

from libs.result import Result, Return, Error, Err
from src.adapters.services.redis_service import RedisService
from src.app.enles_wiki.agents.orchestrator import Orchestrator
from src.app.services.github import GitHub
from src.app.services.unit_of_work import UnitOfWork
from src.domain.models import JobStatus, JobType, RepoStatus
from src.domain.sql_models import Repo, IngestionJob

logger = logging.getLogger(__name__)


@dataclass
class IndexRepoCommand:
    user_id: str
    repo_id: str
    force: bool = False


@dataclass
class IndexRepoResult:
    repo: Repo
    correlation_id: str


class IndexRepoUseCase:
    def __init__(
            self,
            unit_of_work: UnitOfWork,
            orchest: Orchestrator,
            github_service: GitHub,
            redis_service: RedisService,
            supported_languages: list[str],
    ):
        self.unit_of_work = unit_of_work
        self.orchest = orchest
        self.github_service = github_service
        self.redis_service = redis_service
        self.supported_languages = supported_languages

    async def execute(
            self, command: IndexRepoCommand
    ) -> Result[IndexRepoResult, Error]:
        logger.info(f"Index repo command: {command}")
        async with self.unit_of_work as uow:
            # 1. Get User GitHub (needed for token)
            user_github_result = await uow.user_github_repository.find_by_user_id(
                command.user_id
            )

            if user_github_result.is_err():
                return Err(user_github_result.err_value)

            user_github = user_github_result.ok_value
            if not user_github:
                return Err(
                    Error(
                        code="user_github_not_found",
                        message="User has not linked GitHub account",
                    )
                )

            # 2. Get Repo
            repo = await uow.repo_repository.get_by_id(
                repo_id=command.repo_id,
                user_id=user_github.id,
            )
            if not repo:
                return Err(
                    Error(
                        code="repo_not_found",
                        message="Repository not found",
                    )
                )

            # 3. Check for existing pending/in_progress job
            latest_job = await uow.ingestion_job_repository.latest_for_repo(repo.id)
            if latest_job and latest_job.status in [
                JobStatus.pending,
                JobStatus.in_progress,
            ]:
                if command.force:
                    logger.info(
                        f"Force re-indexing: Marking stuck job {latest_job.id} as failed."
                    )
                    await uow.ingestion_job_repository.update_status(
                        job_id=latest_job.id,
                        status=JobStatus.failed,
                        error_log="Force re-indexed by user",
                    )
                else:
                    return Err(
                        Error(
                            code="ingestion_already_in_progress",
                            message="An ingestion job is already in progress for this repository",
                        )
                    )

            # 4. Create new job
            job = IngestionJob(
                repo_id=repo.id,
                job_type=JobType.clone,
                status=JobStatus.pending,
            )
            await uow.ingestion_job_repository.add(job)

            # Set repo status to "pending" immediately so the UI shows a
            # progress bar + the websocket hook joins the repo room before
            # the worker picks up the task. Otherwise the card stays in
            # "not_indexed" until the first worker tick — and by then early
            # progress events are missed.
            await uow.repo_repository.update_status(repo.id, RepoStatus.pending)
            repo.status = RepoStatus.pending.value

        # 6. Global Redis Lock — only one index at a time
        lock_key = "ingest:global_lock"
        is_locked = await self.redis_service.set(
            lock_key, repo.id, expire_seconds=3600, nx=True
        )
        if not is_locked:
            # Push to queue instead of rejecting
            queue_key = "ingest:queue"
            await self.redis_service.rpush(
                queue_key,
                json.dumps({
                    "user_id": command.user_id,
                    "repo_id": command.repo_id,
                    "force": command.force,
                }),
            )
            return Err(
                Error(
                    code="ingestion_queued",
                    message="Another index is in progress. Your request has been queued.",
                )
            )

        try:
            result = await self.orchest.index_project(
                repo=repo,
                job=job,
                github_token=user_github.github_token,
            )

            if result.is_err():
                await self.redis_service.delete(lock_key)
                return result

            correlation_id = result.ok_value.get("correlation_id", repo.id)
            return Return.ok(IndexRepoResult(repo=repo, correlation_id=correlation_id))

        except Exception as e:
            logger.error(f"Failed to trigger indexing: {e}")
            await self.redis_service.delete(lock_key)
            return Err(Error(code="indexing_trigger_failed", message=str(e)))
