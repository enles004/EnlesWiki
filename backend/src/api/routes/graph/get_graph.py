from fastapi import APIRouter, HTTPException

from src.api.schemas.graph import GraphResponse
from src.app.use_cases.graph.get_graph import GetGraphUseCase, GetGraphCommand
from src.dependencies import get_neo4j_storage

router = APIRouter()


@router.get("/{repo_id}", response_model=GraphResponse)
async def get_graph(repo_id: str):
    use_case = GetGraphUseCase(graph=get_neo4j_storage())
    result = await use_case.execute(GetGraphCommand(project_id=repo_id))
    if result.is_err():
        raise HTTPException(status_code=500, detail=result.err_value.message)
    return result.value
