from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING

from libs.result import Result, Error, Return

if TYPE_CHECKING:
    from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class GenerateWikiDocsCommand:
    repo_id: str
    user_id: str


@dataclass
class GenerateWikiDocsResult:
    message: str


class GenerateWikiDocsUseCase:
    """Triggers wiki doc generation via Celery task chain."""

    def __init__(self, unit_of_work: "UnitOfWork"):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: GenerateWikiDocsCommand
    ) -> Result[GenerateWikiDocsResult, Error]:
        """Validate user access and repo status, then trigger Celery doc generation."""
        async with self.unit_of_work as uow:
            ug_result = await uow.user_github_repository.find_by_user_id(
                command.user_id
            )
            if ug_result.is_err():
                return Return.err(ug_result.err_value)
            user_github = ug_result.ok_value
            if not user_github:
                return Return.err(
                    Error(code="unauthorized", message="User GitHub account not found")
                )
            repo = await uow.repo_repository.get_by_id(
                command.repo_id,
                user_github.id,
            )
            if not repo:
                return Return.err(
                    Error(code="repo_not_found", message="Repository not found")
                )

            from src.domain.models import RepoStatus

            if repo.status != RepoStatus.indexed:
                return Return.err(
                    Error(
                        code="repo_not_indexed",
                        message="Repository must be indexed before generating docs",
                    )
                )

            await uow.repo_repository.update_status(repo.id, RepoStatus.wiki_generating.value)
            await uow.repo_repository.set_progress(repo.id, 55.0)

        # Trigger Celery task chain (outside UoW)
        from src.adapters.services.workers.celery.task_queues.wiki_doc_task_queue import (
            plan_wiki_docs_task,
            generate_wiki_docs_task,
        )
        from src.adapters.services.workers.celery.task_queues.docs_index_task_queue import (
            index_wiki_docs_task,
        )
        from celery import chain

        # Extract owner/repo from git_url for reference
        repo_full_name = repo.name
        if repo.git_url and "github.com" in repo.git_url:
            try:
                parts = (
                    repo.git_url.split("github.com")[-1].lstrip("/:").split(".git")[0]
                )
                if "/" in parts:
                    repo_full_name = parts
            except Exception:
                pass

        chain(
            plan_wiki_docs_task.s(command.repo_id),
            generate_wiki_docs_task.s(
                command.repo_id, repo.local_path or "", repo_full_name, repo.name
            ),
            index_wiki_docs_task.s(command.repo_id),
        ).apply_async()

        return Return.ok(
            GenerateWikiDocsResult(
                message="Wiki documentation generation started. Deep analysis will include README, API routes, data models, and dependency graphs."
            )
        )
