import logging
import json
from dataclasses import dataclass

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork
from src.app.enles_wiki.agents.orchestrator import Orchestrator
from src.domain.models import JobType, JobStatus
from src.domain.sql_models import IngestionJob

logger = logging.getLogger(__name__)


@dataclass
class HandleGithubPushCommand:
    clone_url: str
    new_commit_hash: str


@dataclass
class HandleGithubPushResult:
    triggered_count: int


class HandleGithubPushUseCase:
    def __init__(self, unit_of_work: UnitOfWork, orchestrator: Orchestrator, redis_service=None):
        self.unit_of_work = unit_of_work
        self.orchestrator = orchestrator
        self.redis_service = redis_service

    async def execute(
        self, command: HandleGithubPushCommand
    ) -> Result[HandleGithubPushResult, Error]:
        logger.info(f"Executing HandleGithubPushUseCase for {command.clone_url}")

        triggered_count = 0
        async with self.unit_of_work as uow:
            # 1. Find all repos in our system that match this URL
            repos = await uow.repo_repository.find_by_git_url(command.clone_url)

            if not repos:
                logger.info(f"No indexed repos found for {command.clone_url}")
                return Return.ok(HandleGithubPushResult(triggered_count=0))

            for repo in repos:
                # 2. Check for existing pending/in_progress job
                latest_job = await uow.ingestion_job_repository.latest_for_repo(repo.id)
                if latest_job and latest_job.status in [
                    JobStatus.pending,
                    JobStatus.in_progress,
                ]:
                    logger.info(
                        f"Indexing already in progress for repo {repo.id}, skipping webhook trigger."
                    )
                    continue

                # 3. Get User GitHub (needed for token)
                # Note: Repo.user_id stores user_github.id, not the user UUID
                user_github = await uow.user_github_repository.find_by_id(repo.user_id)
                if user_github.is_err() or not user_github.ok_value:
                    logger.warning(f"UserGithub not found for repo {repo.id}")
                    continue
                user_github = user_github.ok_value

                # 4. Create Update Job
                job = IngestionJob(
                    repo_id=repo.id,
                    job_type=JobType.update,
                    status=JobStatus.pending,
                )
                await uow.ingestion_job_repository.add(job)
                await uow.commit()

                # 5. Trigger Orchestrator with incremental flag
                logger.info(f"Triggering incremental update for repo {repo.id}")
                await self.orchestrator.index_project(
                    repo=repo,
                    job=job,
                    github_token=user_github.github_token,
                    incremental=True,
                    new_commit_hash=command.new_commit_hash,
                )
                triggered_count += 1
                
                # 6. Publish to Redis
                if self.redis_service:
                    try:
                        event_data = json.dumps({
                            "type": "update_available",
                            "repo_id": repo.id,
                            "repo_name": getattr(repo, 'name', None),
                        })
                        await self.redis_service.publish(f"repo_updates:{repo.user_id}", event_data)
                        logger.info(f"Published update_available for repo {repo.id} to user {repo.user_id}")
                    except Exception as e:
                        logger.warning(f"Failed to publish update_available event: {e}")

        return Return.ok(HandleGithubPushResult(triggered_count=triggered_count))
