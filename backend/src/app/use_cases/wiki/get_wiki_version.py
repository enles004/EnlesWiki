from dataclasses import dataclass, field
import logging
from typing import TYPE_CHECKING

from libs.result import Result, Error, Return

if TYPE_CHECKING:
    from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class GetWikiVersionCommand:
    repo_id: str
    version: int
    user_id: str


@dataclass
class GetWikiVersionResult:
    repo_id: str
    version: int
    generated_at: str
    toc: list[dict] = field(default_factory=list)
    sections: list[dict] = field(default_factory=list)


class GetWikiVersionUseCase:
    def __init__(self, unit_of_work: "UnitOfWork"):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: GetWikiVersionCommand
    ) -> Result[GetWikiVersionResult, Error]:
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
        doc_version = await version_repo.get_version(command.repo_id, command.version)
        if not doc_version:
            return Return.err(Error(code="not_found", message="Version not found"))

        toc = []
        for s in doc_version.toc:
            section_dict = {
                "id": s.id,
                "title": s.title,
                "slug": s.slug,
                "order": s.order,
                "icon": s.icon,
                "source": s.source,
                "children": [
                    {
                        "id": c.id,
                        "title": c.title,
                        "slug": c.slug,
                        "order": c.order,
                        "icon": c.icon,
                        "source": c.source,
                        "children": [],
                    }
                    for c in s.children
                ],
            }
            toc.append(section_dict)

        sections = []
        for s in doc_version.toc:
            section_content = doc_version.sections.get(s.slug)
            children = []
            for child in s.children:
                child_content = doc_version.sections.get(child.slug)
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
                    "content_markdown": (
                        section_content.content_markdown if section_content else ""
                    ),
                    "verified": (
                        section_content.verified if section_content else False
                    ),
                    "faithfulness_score": (
                        section_content.faithfulness_score if section_content else 0.0
                    ),
                    "children": children,
                }
            )

        return Return.ok(
            GetWikiVersionResult(
                repo_id=command.repo_id,
                version=doc_version.version,
                generated_at=(
                    doc_version.generated_at.isoformat()
                    if doc_version.generated_at
                    else ""
                ),
                toc=toc,
                sections=sections,
            )
        )
