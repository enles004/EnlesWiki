from fastapi import APIRouter

from . import (
    login,
    logout,
    refresh_token,
    link_github,
    unlink_github,
    github_oauth,
    forgot_password,
    verify_otp,
    reset_password,
    change_password,
)

router = APIRouter()
router.include_router(login.router)
router.include_router(logout.router)
router.include_router(refresh_token.router)
router.include_router(link_github.router)
router.include_router(unlink_github.router)
router.include_router(github_oauth.router)
router.include_router(forgot_password.router)
router.include_router(verify_otp.router)
router.include_router(reset_password.router)
router.include_router(change_password.router)
