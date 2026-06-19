from fastapi import APIRouter, status, Depends, HTTPException
import logging

from src.api.auth import get_current_user_id
from src.api.schemas.common import ApiResponse
from src.api.schemas.repos import RepoIndexRequest
from src.app.use_cases.repos.index_repo import IndexRepoUseCase, IndexRepoCommand
from src.dependencies import (
    get_index_repo_use_case,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/repos/{repo_id}/index",
    response_model=ApiResponse[dict],
    status_code=status.HTTP_202_ACCEPTED,
)
async def index_repo(
    repo_id: str,
    payload: RepoIndexRequest,
    user_id=Depends(get_current_user_id),
    use_case: IndexRepoUseCase = Depends(get_index_repo_use_case),
):
    logger.info(f"[index_repo] Received request - user_id={user_id}, repo_id={repo_id}")
    command = IndexRepoCommand(
        user_id=user_id,
        repo_id=str(repo_id),
        force=payload.force,
    )
    result = await use_case.execute(command)
    logger.info(f"[index_repo] UseCase result - is_ok={result.is_ok()}")

    if result.is_err():
        error = result.err_value
        if error.code == "github_access_denied":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=error.message,
            )
        elif error.code == "repo_access_denied":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=error.message,
            )
        elif error.code == "repo_not_found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=error.message,
            )
        elif error.code == "ingestion_already_in_progress":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=error.message,
            )
        elif error.code == "ingestion_locked":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ingestion is already in progress (locked). Please wait.",
            )
        elif error.code == "ingestion_queued":
            return ApiResponse(
                message="Another index is in progress. Your request has been queued.",
                status=status.HTTP_202_ACCEPTED,
                data={
                    "repo_id": repo_id,
                    "status": "queued",
                },
            )
        elif error.code == "user_github_not_found":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=error.message,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=error.message,
            )

    data = result.ok_value

    status_msg = "indexing_started"
    message = (
        "Repository indexing has been queued. Use correlation_id to track progress."
    )

    return ApiResponse(
        message=message,
        status=status.HTTP_202_ACCEPTED,
        data={
            "repo_id": str(data.repo.id),
            "correlation_id": data.correlation_id,
            "status": status_msg,
        },
    )
