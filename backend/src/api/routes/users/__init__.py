from fastapi import APIRouter

from . import me, avatar, update_profile

router = APIRouter()
router.include_router(me.router)
router.include_router(avatar.router)
router.include_router(update_profile.router)
