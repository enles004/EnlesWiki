from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Optional

from libs.result import Result, Error, Return
from src.domain.wiki_doc import WikiDocSectionContent
from src.dependencies import get_wiki_doc_repository

if TYPE_CHECKING:
    from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class GetWikiSectionCommand:
    """Command to retrieve a specific section of a repository's wiki docs."""

    repo_id: str
    section_slug: str
    user_id: str


@dataclass
class GetWikiSectionResult:
    """Result containing the section content and its title."""

    section: WikiDocSectionContent
    section_title: str = ""


class GetWikiSectionUseCase:
    """Retrieve a specific section of a repository's wiki docs."""

    def __init__(self, unit_of_work: "UnitOfWork"):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: GetWikiSectionCommand
    ) -> Result[GetWikiSectionResult, Error]:
        """
        Validate user access and return the requested wiki section.

        Args:
            command: GetWikiSectionCommand with repo_id, section_slug, and user_id.

        Returns:
            Result containing GetWikiSectionResult or Error.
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

            wiki_repo = get_wiki_doc_repository()
            doc = await wiki_repo.get_by_repo_id(command.repo_id)
            if not doc:
                return Return.err(
                    Error(code="not_found", message="Wiki documentation not found")
                )

            section = doc.sections.get(command.section_slug)
            if not section:
                return Return.err(Error(code="not_found", message="Section not found"))

            title = ""
            for s in doc.toc:
                if s.slug == command.section_slug:
                    title = s.title
                    break
                for child in s.children:
                    if child.slug == command.section_slug:
                        title = child.title
                        break
                if title:
                    break

            return Return.ok(GetWikiSectionResult(section=section, section_title=title))
