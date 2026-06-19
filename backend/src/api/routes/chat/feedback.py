import logging

from fastapi import APIRouter, Depends

from libs.result import Error
from src.api.auth import get_current_user_id
from src.api.schemas.chat import ChatFeedbackRequest, ChatFeedbackResponse
from src.app.use_cases.chat.submit_feedback import (
    SubmitFeedbackUseCase,
    SubmitFeedbackCommand,
)
from src.dependencies import get_unit_of_work
from src.api.error import ClientError

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/feedback", response_model=ChatFeedbackResponse)
async def submit_feedback(
    payload: ChatFeedbackRequest,
    user_id=Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    use_case = SubmitFeedbackUseCase(unit_of_work)
    command = SubmitFeedbackCommand(
        user_id=user_id,
        repo_id=payload.repo_id,
        query=payload.query,
        answer=payload.answer,
        feedback=payload.feedback,
        comment=payload.comment,
        message_id=payload.message_id,
        session_id=payload.session_id,
        correction=payload.correction,
    )
    result = await use_case.execute(command)
    if result.is_err():
        raise ClientError(result.err_value)
    fb = result.ok_value
    return ChatFeedbackResponse(
        id=fb.id,
        feedback=fb.feedback,
        correction_generated=fb.correction_generated,
    )
