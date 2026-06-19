from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING

from libs.result import Result, Error, Return

if TYPE_CHECKING:
    from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class RegenerateSectionCommand:
    repo_id: str
    section_slug: str
    user_id: str


@dataclass
class RegenerateSectionResult:
    message: str


class RegenerateWikiSectionUseCase:
    """Triggers single wiki section regeneration via Celery task."""

    def __init__(self, unit_of_work: "UnitOfWork"):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: RegenerateSectionCommand
    ) -> Result[RegenerateSectionResult, Error]:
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
            repo = await uow.repo_repository.get_by_id(command.repo_id, user_github.id)
            if not repo:
                return Return.err(
                    Error(code="not_found", message="Repository not found")
                )

            from src.domain.models import RepoStatus

            if repo.status != RepoStatus.indexed:
                return Return.err(
                    Error(code="repo_not_indexed", message="Repository must be indexed")
                )

        from src.adapters.services.workers.celery.task_queues.wiki_doc_task_queue import (
            regenerate_wiki_section_task,
        )

        regenerate_wiki_section_task.delay(
            command.repo_id,
            command.section_slug,
            repo.local_path or "",
            repo.name,
        )

        return Return.ok(
            RegenerateSectionResult(
                message=f"Section '{command.section_slug}' regeneration started"
            )
        )
