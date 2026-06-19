from fastapi import APIRouter, HTTPException

from src.api.schemas.graph import GraphStats
from src.app.use_cases.graph.get_stats import GetGraphStatsUseCase, GetGraphStatsCommand
from src.dependencies import get_neo4j_storage

router = APIRouter()


@router.get("/{repo_id}/stats", response_model=GraphStats)
async def get_stats(repo_id: str):
    use_case = GetGraphStatsUseCase(graph=get_neo4j_storage())
    result = await use_case.execute(GetGraphStatsCommand(project_id=repo_id))
    if result.is_err():
        raise HTTPException(status_code=500, detail=result.err_value.message)
    return result.value
