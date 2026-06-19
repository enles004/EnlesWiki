from fastapi import APIRouter, Depends, status

from src.api.auth import get_current_admin_user
from src.api.error import ServerError
from src.api.schemas.common import ApiResponse, PaginatedResponse
from src.app.use_cases.admin.feedback import ListFeedbackUseCase, ListFeedbackCommand
from src.adapters.storage.mongo import get_mongo_db

router = APIRouter()


@router.get("/feedback")
async def list_feedback(
    page: int = 1,
    page_size: int = 20,
    admin_id: str = Depends(get_current_admin_user),
):
    mongo_db = get_mongo_db()
    command = ListFeedbackCommand(page=page, page_size=page_size)
    use_case = ListFeedbackUseCase(mongo_db)
    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(base_error=result.err_value)

    return ApiResponse(
        message="Feedback retrieved",
        status=status.HTTP_200_OK,
        data=PaginatedResponse(
            items=result.ok_value.feedback,
            total=result.ok_value.total,
            page=page,
            page_size=page_size,
        ),
    )
