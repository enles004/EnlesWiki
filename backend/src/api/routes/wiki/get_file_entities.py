from fastapi import APIRouter, status, Depends

from src.api.auth import get_current_user_id
from src.api.error import ServerError
from src.api.schemas.common import ApiResponse
from src.api.schemas.wiki import FileEntitiesResponse
from src.app.use_cases.wiki.get_file_entities import (
    GetFileEntitiesUseCase,
    GetFileEntitiesCommand,
)
from src.dependencies import get_neo4j_storage

router = APIRouter()


@router.get(
    "/wiki/{repo_id}/file/{file_path:path}",
    response_model=ApiResponse[FileEntitiesResponse],
    status_code=status.HTTP_200_OK,
)
async def get_file_entities(
    repo_id: str,
    file_path: str,
    user_id: str = Depends(get_current_user_id),
    graph=Depends(get_neo4j_storage),
):
    """
    List all code entities within a single file.
    """
    use_case = GetFileEntitiesUseCase(graph=graph)
    command = GetFileEntitiesCommand(repo_id=repo_id, file_path=file_path)
    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    r = result.ok_value
    return ApiResponse(
        message="File entities retrieved successfully",
        status=status.HTTP_200_OK,
        data=FileEntitiesResponse(file_path=r.file_path, entities=r.entities),
    )
