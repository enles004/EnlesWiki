from fastapi import APIRouter, status, Depends, Query

from src.api.auth import get_current_user_id
from src.api.error import ServerError
from src.api.schemas.common import ApiResponse
from src.api.schemas.wiki import SearchResponse
from src.app.use_cases.wiki.search_entities import (
    SearchEntitiesUseCase,
    SearchEntitiesCommand,
)
from src.dependencies import get_neo4j_storage

router = APIRouter()


@router.get(
    "/wiki/{repo_id}/search",
    response_model=ApiResponse[SearchResponse],
    status_code=status.HTTP_200_OK,
)
async def search_entities(
    repo_id: str,
    q: str = Query(..., description="Search query string"),
    type: str | None = Query(None, description="Entity type filter"),
    user_id: str = Depends(get_current_user_id),
    graph=Depends(get_neo4j_storage),
):
    """
    Search code entities by name within a repository.
    """
    use_case = SearchEntitiesUseCase(graph=graph)
    command = SearchEntitiesCommand(repo_id=repo_id, query=q, entity_type=type)
    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    return ApiResponse(
        message="Search completed successfully",
        status=status.HTTP_200_OK,
        data=SearchResponse(results=result.ok_value.results),
    )
