from fastapi import APIRouter

from . import stream, crud

router = APIRouter()
router.include_router(stream.router)
router.include_router(crud.router)
