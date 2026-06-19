from fastapi import APIRouter, Depends

from src.api.auth import get_current_user_id
from src.api.schemas.common import ApiResponse
from src.dependencies import get_session_graph_repository
from src.app.use_cases.chat.get_session_graph import (
    GetSessionGraphUseCase,
    GetSessionGraphCommand,
)
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()


class GraphNodeResponse(BaseModel):
    id: str
    label: str
    type: str
    file_path: str = ""
    start_line: Optional[int] = None


class GraphEdgeResponse(BaseModel):
    source: str
    target: str
    type: str


class SessionGraphResponse(BaseModel):
    nodes: List[GraphNodeResponse]
    edges: List[GraphEdgeResponse]


@router.get(
    "/sessions/{session_id}/graph",
    response_model=ApiResponse[SessionGraphResponse],
)
async def get_session_graph(
    session_id: str,
    user_id=Depends(get_current_user_id),
):
    use_case = GetSessionGraphUseCase(
        session_graph_repository=get_session_graph_repository()
    )
    result = await use_case.execute(GetSessionGraphCommand(session_id=session_id))

    ok = result.ok_value
    return ApiResponse(
        message="ok",
        status=200,
        data=SessionGraphResponse(
            nodes=[GraphNodeResponse(**n) for n in ok.nodes],
            edges=[GraphEdgeResponse(**e) for e in ok.edges],
        ),
    )
