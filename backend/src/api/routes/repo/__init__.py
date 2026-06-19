from fastapi import APIRouter

from . import (
    add_repo_from_github,
    index_repo,
    list_repo,
    get_log_repo,
    get_repo,
    get_repo_status,
    delete_repo,
    check_update,
    progress,
    updates_stream,
)

router = APIRouter()
router.include_router(add_repo_from_github.router)
router.include_router(index_repo.router)
router.include_router(list_repo.router)
router.include_router(get_log_repo.router)
router.include_router(get_repo.router)
router.include_router(get_repo_status.router)
router.include_router(delete_repo.router)
router.include_router(check_update.router)
router.include_router(progress.router)
router.include_router(updates_stream.router)
