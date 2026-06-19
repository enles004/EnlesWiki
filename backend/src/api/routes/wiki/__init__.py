from fastapi import APIRouter

from . import get_tree, get_entity, get_file_entities, search_entities, docs_routes

router = APIRouter()
router.include_router(get_tree.router)
router.include_router(get_entity.router)
router.include_router(get_file_entities.router)
router.include_router(search_entities.router)
router.include_router(docs_routes.router)
