from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING

from libs.result import Result, Error, Return

if TYPE_CHECKING:
    from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class GetWikiVersionsCommand:
    repo_id: str
    user_id: str


@dataclass
class VersionSummary:
    version: int
    generated_at: str
    section_count: int


@dataclass
class GetWikiVersionsResult:
    versions: list[VersionSummary]


class GetWikiVersionsUseCase:
    def __init__(self, unit_of_work: "UnitOfWork"):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: GetWikiVersionsCommand
    ) -> Result[GetWikiVersionsResult, Error]:
        async with self.unit_of_work as uow:
            ug_result = await uow.user_github_repository.find_by_user_id(
                command.user_id
            )
            if ug_result.is_err():
                return Return.err(ug_result.err_value)
            user_github = ug_result.ok_value
            if not user_github:
                return Return.err(Error(code="unauthorized", message="Unauthorized"))
            repo = await uow.repo_repository.get_by_id(command.repo_id, user_github.id)
            if not repo:
                return Return.err(
                    Error(code="not_found", message="Repository not found")
                )

        from src.dependencies import get_wiki_doc_version_repository

        version_repo = get_wiki_doc_version_repository()
        versions = await version_repo.get_versions(command.repo_id, limit=10)

        summaries = [
            VersionSummary(
                version=v.version,
                generated_at=v.generated_at.isoformat() if v.generated_at else "",
                section_count=len(v.sections),
            )
            for v in versions
        ]
        return Return.ok(GetWikiVersionsResult(versions=summaries))
