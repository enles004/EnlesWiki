from fastapi import APIRouter, Depends, status, HTTPException

from src.app.use_cases.repos.delete_repo import DeleteRepoUseCase, DeleteRepoCommand
from src.app.services.unit_of_work import UnitOfWork
from src.dependencies import (
    get_unit_of_work,
    get_qdrant_storage,
    get_neo4j_storage,
    get_wiki_doc_repository,
    get_wiki_doc_version_repository,
)
from src.app.enles_wiki.vector import Vector
from src.app.enles_wiki.graph import Graph
from src.api.auth import get_user_with_repo_access
from src.api.schemas.common import ApiResponse

router = APIRouter()


@router.delete("/repos/{repo_id}", status_code=status.HTTP_200_OK)
async def delete_repo(
    repo_id: str,
    user_id: str = Depends(get_user_with_repo_access),
    uow: UnitOfWork = Depends(get_unit_of_work),
    vector_storage: Vector = Depends(get_qdrant_storage),
    graph_storage: Graph = Depends(get_neo4j_storage),
):

    use_case = DeleteRepoUseCase(
        uow,
        vector_storage,
        graph_storage,
        wiki_doc_repository=get_wiki_doc_repository(),
        wiki_doc_version_repository=get_wiki_doc_version_repository(),
    )
    command = DeleteRepoCommand(user_id=user_id, repo_id=repo_id)
    result = await use_case.execute(command)

    if result.is_err():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(result.err_value)
        )

    return ApiResponse(
        message="Repo deleted successfully", status=status.HTTP_200_OK, data=repo_id
    )
