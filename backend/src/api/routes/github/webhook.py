import json
import logging
from fastapi import APIRouter, Header, Request, Depends

from libs.result import is_err
from src.api.error import ServerError
from src.app.use_cases.github.handle_push import (
    HandleGithubPushUseCase,
    HandleGithubPushCommand,
)
from src.dependencies import get_unit_of_work, get_orchestrator, get_redis_service

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/webhook")
async def github_webhook(
    request: Request,
    x_github_event: str = Header(...),
    uow=Depends(get_unit_of_work),
    orchestrator=Depends(get_orchestrator),
    redis=Depends(get_redis_service),
):
    if x_github_event != "push":
        return {"message": "Event ignored"}

    payload = await request.json()

    repo_info = payload.get("repository", {})
    clone_url = repo_info.get("clone_url")
    new_commit_hash = payload.get("after")
    ref = payload.get("ref", "")

    if not clone_url or not new_commit_hash:
        return {"message": "Invalid payload"}

    # Only process pushes to the default branch (main)
    if not ref.startswith("refs/heads/main"):
        logger.info(f"Ignoring push to non-main branch: {ref}")
        return {"message": "Event ignored: not main branch"}

    logger.info(f"Webhook received: push to {clone_url}, new_hash={new_commit_hash}")

    command = HandleGithubPushCommand(
        clone_url=clone_url, new_commit_hash=new_commit_hash
    )
    use_case = HandleGithubPushUseCase(uow, orchestrator, redis_service=redis)
    result = await use_case.execute(command)

    if is_err(result):
        raise ServerError(base_error=result.value)

    result_value = result.value

    return {
        "message": "Updates processed",
        "triggered_count": result_value.triggered_count,
    }
