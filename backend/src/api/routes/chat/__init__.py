from fastapi import APIRouter
from . import (
    answer,
    list_sessions,
    list_messages,
    delete_session,
    session_graph,
    feedback,
)

router = APIRouter()
router.include_router(answer.router)
router.include_router(list_sessions.router)
router.include_router(list_messages.router)
router.include_router(delete_session.router)
router.include_router(session_graph.router)
router.include_router(feedback.router)
