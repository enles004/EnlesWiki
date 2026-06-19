from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from src.api.auth import get_current_user_id
from src.api.error import ClientError, ServerError
from src.api.schemas.common import ApiResponse
from src.dependencies import get_unit_of_work
from libs.result import Error
from src.app.use_cases.wiki.get_wiki_docs import GetWikiDocsUseCase, GetWikiDocsCommand
from src.app.use_cases.wiki.get_wiki_section import (
    GetWikiSectionUseCase,
    GetWikiSectionCommand,
)
from src.app.use_cases.wiki.regenerate_section import (
    RegenerateWikiSectionUseCase,
    RegenerateSectionCommand,
)
from src.app.use_cases.wiki.generate_wiki_docs import (
    GenerateWikiDocsUseCase,
    GenerateWikiDocsCommand,
)
from src.app.use_cases.wiki.get_wiki_docs_full import (
    GetWikiDocsFullUseCase,
    GetWikiDocsFullCommand,
)
from src.app.use_cases.wiki.get_wiki_versions import (
    GetWikiVersionsUseCase,
    GetWikiVersionsCommand,
)
from src.app.use_cases.wiki.get_wiki_version import (
    GetWikiVersionUseCase,
    GetWikiVersionCommand,
)

router = APIRouter()


class TOCItem(BaseModel):
    """Table of contents entry."""

    id: str
    title: str
    slug: str
    order: int
    icon: str
    source: Optional[List[str]] = None
    children: List["TOCItem"] = []


TOCItem.model_rebuild()


class TOCResponse(BaseModel):
    """Response containing the wiki table of contents."""

    toc: List[TOCItem]


class ChildSection(BaseModel):
    """A child section with its content."""

    slug: str
    title: str
    content_markdown: str


class SectionFull(BaseModel):
    """A full section with metadata and child sections."""

    slug: str
    title: str
    order: int
    content_markdown: str
    verified: bool = False
    faithfulness_score: float = 0.0
    external_sources: List[str] = []
    children: List[ChildSection]


class FullDocsResponse(BaseModel):
    """Response containing all wiki docs content."""

    repo_id: str
    repo_name: str
    generated_at: str
    toc: List[TOCItem]
    sections: List[SectionFull]


class VersionItem(BaseModel):
    version: int
    generated_at: str
    section_count: int


class VersionsResponse(BaseModel):
    versions: list[VersionItem]


class VersionFullResponse(BaseModel):
    repo_id: str
    version: int
    generated_at: str
    toc: list[TOCItem]
    sections: list[SectionFull]


class SectionContent(BaseModel):
    """Content and metadata for a single wiki section."""

    content_markdown: str
    last_updated: datetime


class SectionResponse(BaseModel):
    """Response wrapping a single wiki section."""

    section: SectionContent
    section_title: str


class GenerateResponse(BaseModel):
    """Response from a wiki generation trigger."""

    message: str


def _map_wiki_error(error: Error) -> ClientError | ServerError:
    """Map use case error codes to the appropriate HTTP exception."""
    if error.code == "unauthorized":
        return ClientError(base_error=error, status_code=status.HTTP_401_UNAUTHORIZED)
    if error.code == "not_found":
        return ClientError(base_error=error, status_code=status.HTTP_404_NOT_FOUND)
    if error.code == "wiki_generating":
        return ClientError(base_error=error, status_code=status.HTTP_409_CONFLICT)
    return ServerError(base_error=error)


@router.get("/wiki/{repo_id}/docs", status_code=status.HTTP_200_OK)
async def get_wiki_docs(
    repo_id: str,
    user_id: str = Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    """Get the table of contents for a repository's wiki docs."""
    use_case = GetWikiDocsUseCase(unit_of_work=unit_of_work)
    result = await use_case.execute(
        GetWikiDocsCommand(repo_id=repo_id, user_id=user_id)
    )

    if result.is_err():
        raise _map_wiki_error(result.err_value)

    toc_items = [
        TOCItem(
            id=s.id,
            title=s.title,
            slug=s.slug,
            order=s.order,
            icon=s.icon,
            source=s.source,
        )
        for s in result.ok_value.toc
    ]
    return ApiResponse(message="ok", status=200, data=TOCResponse(toc=toc_items))


@router.get("/wiki/{repo_id}/docs/full", status_code=status.HTTP_200_OK)
async def get_wiki_docs_full(
    repo_id: str,
    user_id: str = Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    """Get all wiki docs content (TOC + all sections) in a single call."""
    use_case = GetWikiDocsFullUseCase(unit_of_work=unit_of_work)
    result = await use_case.execute(
        GetWikiDocsFullCommand(repo_id=repo_id, user_id=user_id)
    )

    if result.is_err():
        raise _map_wiki_error(result.err_value)

    full_result = result.ok_value
    if not full_result.sections:
        raise ClientError(
            base_error=Error(
                code="not_found", message="Wiki documentation not generated yet"
            ),
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return ApiResponse(
        message="ok",
        status=200,
        data=FullDocsResponse(
            repo_id=full_result.repo_id,
            repo_name=full_result.repo_name,
            generated_at=full_result.generated_at,
            toc=full_result.toc,
            sections=[
                SectionFull(
                    slug=s["slug"],
                    title=s["title"],
                    order=s["order"],
                    content_markdown=s["content_markdown"],
                    verified=s.get("verified", False),
                    faithfulness_score=s.get("faithfulness_score", 0.0),
                    external_sources=s.get("external_sources", []),
                    children=[ChildSection(**c) for c in s["children"]],
                )
                for s in full_result.sections
            ],
        ),
    )


@router.get("/wiki/{repo_id}/docs/versions", status_code=status.HTTP_200_OK)
async def get_wiki_versions(
    repo_id: str,
    user_id: str = Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    """List wiki doc versions for a repository."""
    use_case = GetWikiVersionsUseCase(unit_of_work=unit_of_work)
    result = await use_case.execute(
        GetWikiVersionsCommand(repo_id=repo_id, user_id=user_id)
    )
    if result.is_err():
        raise _map_wiki_error(result.err_value)
    return ApiResponse(
        message="ok",
        status=200,
        data=VersionsResponse(
            versions=[
                VersionItem(
                    version=v.version,
                    generated_at=v.generated_at,
                    section_count=v.section_count,
                )
                for v in result.ok_value.versions
            ]
        ),
    )


@router.get(
    "/wiki/{repo_id}/docs/versions/{version:int}", status_code=status.HTTP_200_OK
)
async def get_wiki_version(
    repo_id: str,
    version: int,
    user_id: str = Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    """Get a specific wiki doc version."""
    use_case = GetWikiVersionUseCase(unit_of_work=unit_of_work)
    result = await use_case.execute(
        GetWikiVersionCommand(repo_id=repo_id, version=version, user_id=user_id)
    )
    if result.is_err():
        raise _map_wiki_error(result.err_value)
    v = result.ok_value
    return ApiResponse(
        message="ok",
        status=200,
        data=VersionFullResponse(
            repo_id=v.repo_id,
            version=v.version,
            generated_at=v.generated_at,
            toc=v.toc,
            sections=[SectionFull(**s) for s in v.sections],
        ),
    )


@router.post(
    "/wiki/{repo_id}/docs/{section_slug}/regenerate", status_code=status.HTTP_200_OK
)
async def regenerate_wiki_section(
    repo_id: str,
    section_slug: str,
    user_id: str = Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    """Regenerate a single wiki doc section."""
    use_case = RegenerateWikiSectionUseCase(unit_of_work=unit_of_work)
    result = await use_case.execute(
        RegenerateSectionCommand(
            repo_id=repo_id, section_slug=section_slug, user_id=user_id
        )
    )

    if result.is_err():
        error = result.err_value
        if error.code in (
            "repo_not_found",
            "repo_not_indexed",
            "unauthorized",
            "not_found",
        ):
            raise ClientError(base_error=error)
        raise ServerError(base_error=error)

    return ApiResponse(
        message="ok", status=200, data=GenerateResponse(message=result.ok_value.message)
    )


@router.get("/wiki/{repo_id}/docs/{section_slug}", status_code=status.HTTP_200_OK)
async def get_wiki_section(
    repo_id: str,
    section_slug: str,
    user_id: str = Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    """Get a specific section of a repository's wiki docs."""
    use_case = GetWikiSectionUseCase(unit_of_work=unit_of_work)
    result = await use_case.execute(
        GetWikiSectionCommand(
            repo_id=repo_id, section_slug=section_slug, user_id=user_id
        )
    )

    if result.is_err():
        raise _map_wiki_error(result.err_value)

    ok = result.ok_value
    return ApiResponse(
        message="ok",
        status=200,
        data=SectionResponse(
            section=SectionContent(
                content_markdown=ok.section.content_markdown,
                last_updated=ok.section.last_updated,
            ),
            section_title=ok.section_title,
        ),
    )


@router.post("/wiki/{repo_id}/docs/generate", status_code=status.HTTP_200_OK)
async def generate_wiki_docs(
    repo_id: str,
    user_id: str = Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    """Trigger wiki doc generation for a repository."""
    use_case = GenerateWikiDocsUseCase(unit_of_work=unit_of_work)
    result = await use_case.execute(
        GenerateWikiDocsCommand(repo_id=repo_id, user_id=user_id)
    )

    if result.is_err():
        error = result.err_value
        if error.code in ("repo_not_found", "repo_not_indexed", "unauthorized"):
            raise ClientError(base_error=error)
        raise ServerError(base_error=error)

    return ApiResponse(
        message="ok", status=200, data=GenerateResponse(message=result.ok_value.message)
    )
