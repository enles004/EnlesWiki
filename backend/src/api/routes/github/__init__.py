from fastapi import APIRouter
from . import list_repo_from_github, webhook

router = APIRouter()
router.include_router(list_repo_from_github.router)
router.include_router(webhook.router)
