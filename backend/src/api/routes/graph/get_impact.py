from fastapi import APIRouter, HTTPException, Query

from src.api.schemas.graph import ImpactResponse
from src.app.use_cases.graph.get_impact import GetImpactUseCase, GetImpactCommand
from src.dependencies import get_graph_traversal_service

router = APIRouter()


@router.get("/{repo_id}/impact", response_model=ImpactResponse)
async def get_impact(
    repo_id: str,
    node: str = Query(...),
    depth: int = Query(3),
):
    use_case = GetImpactUseCase(traversal=get_graph_traversal_service())
    result = await use_case.execute(
        GetImpactCommand(project_id=repo_id, node_id=node, depth=depth)
    )
    if result.is_err():
        raise HTTPException(status_code=500, detail=result.err_value.message)
    return result.value
