from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING

from libs.result import Result, Error, Return
from src.domain.wiki_doc import WikiDocSection
from src.dependencies import get_wiki_doc_repository

if TYPE_CHECKING:
    from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class GetWikiDocsCommand:
    """Command to retrieve a repository's wiki table of contents."""

    repo_id: str
    user_id: str


@dataclass
class GetWikiDocsResult:
    """Result containing the wiki table of contents."""

    toc: list[WikiDocSection]


class GetWikiDocsUseCase:
    """Retrieve the table of contents for a repository's wiki docs."""

    def __init__(self, unit_of_work: "UnitOfWork"):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: GetWikiDocsCommand
    ) -> Result[GetWikiDocsResult, Error]:
        """
        Validate user access and return the wiki TOC.

        Args:
            command: GetWikiDocsCommand with repo_id and user_id.

        Returns:
            Result containing GetWikiDocsResult or Error.
        """
        async with self.unit_of_work as uow:
            ug_result = await uow.user_github_repository.find_by_user_id(command.user_id)
            if ug_result.is_err():
                return Return.err(ug_result.err_value)
            user_github = ug_result.ok_value
            if not user_github:
                return Return.err(
                    Error(code="unauthorized", message="User GitHub account not found")
                )
            repo = await uow.repo_repository.get_by_id(command.repo_id, user_github.id)
            if not repo:
                return Return.err(Error(code="not_found", message="Repository not found"))
            if repo.status == "wiki_generating":
                return Return.err(
                    Error(code="wiki_generating", message="Wiki documentation is currently being generated")
                )
            wiki_repo = get_wiki_doc_repository()
            doc = await wiki_repo.get_by_repo_id(command.repo_id)
            if not doc:
                return Return.ok(GetWikiDocsResult(toc=[]))
            return Return.ok(GetWikiDocsResult(toc=doc.toc))
