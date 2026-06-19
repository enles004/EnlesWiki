from fastapi import APIRouter, status, Depends

from src.api.auth import get_current_user_id
from src.api.error import ClientError, ServerError
from src.api.schemas.common import ApiResponse
from src.api.schemas.wiki import EntityDetail
from src.app.use_cases.wiki.get_entity import GetEntityUseCase, GetEntityCommand
from src.dependencies import get_neo4j_storage

router = APIRouter()


@router.get(
    "/wiki/{repo_id}/entity/{node_id:path}",
    response_model=ApiResponse[EntityDetail],
    status_code=status.HTTP_200_OK,
)
async def get_entity(
    repo_id: str,
    node_id: str,
    user_id: str = Depends(get_current_user_id),
    graph=Depends(get_neo4j_storage),
):
    """
    Retrieve full details for a single code entity.
    """
    use_case = GetEntityUseCase(graph=graph)
    command = GetEntityCommand(repo_id=repo_id, node_id=node_id)
    result = await use_case.execute(command)

    if result.is_err():
        error = result.err_value
        if error.code == "entity_not_found":
            raise ClientError(base_error=error, status_code=status.HTTP_404_NOT_FOUND)
        raise ServerError(base_error=error)

    return ApiResponse(
        message="Entity retrieved successfully",
        status=status.HTTP_200_OK,
        data=EntityDetail(**result.ok_value.entity),
    )
