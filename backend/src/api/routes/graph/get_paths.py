from fastapi import APIRouter, HTTPException, Query

from src.api.schemas.graph import PathResponse
from src.app.use_cases.graph.get_paths import GetPathsUseCase, GetPathsCommand
from src.dependencies import get_graph_traversal_service

router = APIRouter()


@router.get("/{repo_id}/paths", response_model=PathResponse)
async def get_paths(
    repo_id: str,
    from_id: str = Query(..., alias="from"),
    to_id: str = Query(..., alias="to"),
):
    use_case = GetPathsUseCase(traversal=get_graph_traversal_service())
    result = await use_case.execute(
        GetPathsCommand(project_id=repo_id, from_id=from_id, to_id=to_id)
    )
    if result.is_err():
        raise HTTPException(status_code=500, detail=result.err_value.message)
    return result.value
