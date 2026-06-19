from fastapi import APIRouter, status, Depends

from src.api.auth import get_current_user_id
from src.api.error import ClientError, ServerError
from src.api.schemas.common import ApiResponse
from src.api.schemas.wiki import FileTreeResponse
from src.app.use_cases.wiki.get_tree import GetTreeUseCase, GetTreeCommand
from src.dependencies import get_neo4j_storage, get_unit_of_work

router = APIRouter()


@router.get(
    "/wiki/{repo_id}/tree",
    response_model=ApiResponse[FileTreeResponse],
    status_code=status.HTTP_200_OK,
)
async def get_tree(
    repo_id: str,
    user_id: str = Depends(get_current_user_id),
    graph=Depends(get_neo4j_storage),
    unit_of_work=Depends(get_unit_of_work),
):
    """
    Return a nested file tree with code entities for a repository.
    """
    use_case = GetTreeUseCase(graph=graph, unit_of_work=unit_of_work)
    command = GetTreeCommand(user_id=user_id, repo_id=repo_id)
    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    r = result.ok_value
    return ApiResponse(
        message="Tree retrieved successfully",
        status=status.HTTP_200_OK,
        data=FileTreeResponse(
            repo_id=r.repo_id,
            repo_name=r.repo_name,
            tree=r.tree,
        ),
    )
