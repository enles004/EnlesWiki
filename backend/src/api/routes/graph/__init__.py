from fastapi import APIRouter

from . import get_graph, get_stats, get_paths, get_impact, get_circular

router = APIRouter()
router.include_router(get_graph.router)
router.include_router(get_stats.router)
router.include_router(get_paths.router)
router.include_router(get_impact.router)
router.include_router(get_circular.router)
