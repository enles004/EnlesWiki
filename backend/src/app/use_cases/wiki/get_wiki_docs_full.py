from dataclasses import dataclass, field
import logging
from typing import TYPE_CHECKING

from libs.result import Result, Error, Return
from src.dependencies import get_wiki_doc_repository

if TYPE_CHECKING:
    from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class GetWikiDocsFullCommand:
    """Command to retrieve all wiki docs content in a single call."""

    repo_id: str
    user_id: str


@dataclass
class GetWikiDocsFullResult:
    """Result containing TOC and all sections."""

    repo_id: str
    repo_name: str = ""
    generated_at: str = ""
    toc: list[dict] = field(default_factory=list)
    sections: list[dict] = field(default_factory=list)


class GetWikiDocsFullUseCase:
    """Retrieve all wiki docs content (TOC + all sections) in a single call."""

    def __init__(self, unit_of_work: "UnitOfWork"):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: GetWikiDocsFullCommand
    ) -> Result[GetWikiDocsFullResult, Error]:
        """
        Execute the get wiki docs full use case.

        Args:
            command: GetWikiDocsFullCommand containing repo_id

        Returns:
            Result containing GetWikiDocsFullResult or Error
        """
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
            if repo.status == "wiki_generating":
                return Return.err(
                    Error(code="wiki_generating", message="Wiki documentation is currently being generated")
                )

        wiki_repo = get_wiki_doc_repository()
        doc = await wiki_repo.get_by_repo_id(command.repo_id)
        if not doc:
            logger.warning(f"No wiki doc found for repo_id={command.repo_id}")
            return Return.ok(GetWikiDocsFullResult(repo_id=command.repo_id))

        logger.info(
            f"Wiki doc loaded for repo_id={command.repo_id}: toc={len(doc.toc)}, sections={len(doc.sections)}"
        )

        # Build TOC (serializable dict)
        toc = []
        for s in doc.toc:
            section_dict = {
                "id": s.id,
                "title": s.title,
                "slug": s.slug,
                "order": s.order,
                "icon": s.icon,
                "source": s.source,
                "children": [],
            }
            for child in s.children:
                section_dict["children"].append(
                    {
                        "id": child.id,
                        "title": child.title,
                        "slug": child.slug,
                        "order": child.order,
                        "icon": child.icon,
                        "source": child.source,
                        "children": [],
                    }
                )
            toc.append(section_dict)

        # Build sections list
        sections = []
        for s in doc.toc:
            section_content = doc.sections.get(s.slug)
            content_markdown = (
                section_content.content_markdown if section_content else ""
            )

            children = []
            for child in s.children:
                # Try multiple key formats for backward compatibility:
                # 1. compound slug with hyphen: "overview-what-is-boss-watch" (new format)
                # 2. compound slug with slash:  "overview/what-is-boss-watch" (old format)
                # 3. bare child slug:           "what-is-boss-watch" (even older)
                bare_slug = child.slug.removeprefix(f"{s.slug}-")
                child_content = (
                    doc.sections.get(child.slug)
                    or doc.sections.get(f"{s.slug}/{bare_slug}")
                    or doc.sections.get(bare_slug)
                )
                children.append(
                    {
                        "slug": child.slug,
                        "title": child.title,
                        "content_markdown": (
                            child_content.content_markdown if child_content else ""
                        ),
                    }
                )

            sections.append(
                {
                    "slug": s.slug,
                    "title": s.title,
                    "order": s.order,
                    "content_markdown": content_markdown,
                    "verified": section_content.verified if section_content else False,
                    "faithfulness_score": (
                        section_content.faithfulness_score if section_content else 0.0
                    ),
                    "external_sources": (
                        section_content.external_sources if section_content else []
                    ),
                    "children": children,
                }
            )

        return Return.ok(
            GetWikiDocsFullResult(
                repo_id=command.repo_id,
                generated_at=(doc.generated_at.isoformat() if doc.generated_at else ""),
                toc=toc,
                sections=sections,
            )
        )
