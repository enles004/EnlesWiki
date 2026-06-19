from fastapi import APIRouter, HTTPException

from src.api.schemas.graph import CircularResponse
from src.app.use_cases.graph.get_circular import GetCircularUseCase, GetCircularCommand
from src.dependencies import get_graph_traversal_service

router = APIRouter()


@router.get("/{repo_id}/circular", response_model=CircularResponse)
async def get_circular(repo_id: str):
    use_case = GetCircularUseCase(traversal=get_graph_traversal_service())
    result = await use_case.execute(GetCircularCommand(project_id=repo_id))
    if result.is_err():
        raise HTTPException(status_code=500, detail=result.err_value.message)
    return result.value
