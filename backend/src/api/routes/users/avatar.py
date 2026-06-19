import logging
import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, UploadFile, File, status
from pydantic import BaseModel

from libs.result import Error
from src.api.auth import get_current_user_id
from src.api.error import ClientError, ServerError
from src.api.schemas.common import ApiResponse
from src.dependencies import get_unit_of_work
from src.app.use_cases.users.upload_avatar import UploadAvatarUseCase, UploadAvatarCommand

router = APIRouter()

logger = logging.getLogger(__name__)

BACKEND_ROOT = Path(os.path.dirname(__file__)).parent.parent.parent.parent
STATIC_DIR = BACKEND_ROOT / "static"
AVATAR_DIR = STATIC_DIR / "avatars"
AVATAR_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
MAX_SIZE = 2 * 1024 * 1024  # 2MB


class AvatarResponse(BaseModel):
    """Response containing the uploaded avatar URL."""

    avatar_url: str


@router.post("/users/avatar", response_model=ApiResponse[AvatarResponse])
async def upload_avatar(
    file: UploadFile = File(...),
    user_id=Depends(get_current_user_id),
    unit_of_work=Depends(get_unit_of_work),
):
    """Upload or update the current user's avatar image."""
    logger.info("Request: upload_avatar for user_id='%s'", user_id)

    if file.content_type not in ALLOWED_TYPES:
        raise ClientError(
            base_error=Error(
                code="invalid_file_type",
                message=f"File type '{file.content_type}' is not allowed.",
                reason="Use JPEG, PNG, GIF, or WebP.",
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    content = await file.read()
    if len(content) > MAX_SIZE:
        raise ClientError(
            base_error=Error(
                code="file_too_large",
                message="File size exceeds 2MB limit.",
                reason="Please choose a smaller image.",
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    use_case = UploadAvatarUseCase(unit_of_work=unit_of_work)
    result = await use_case.execute(
        UploadAvatarCommand(
            user_id=user_id,
            filename=file.filename or "",
        )
    )

    if result.is_err():
        error = result.err_value
        if error.code == "user_not_found":
            raise ClientError(base_error=error, status_code=status.HTTP_404_NOT_FOUND)
        raise ServerError(base_error=error)

    ok = result.ok_value

    if ok.old_avatar_filename:
        old_path = AVATAR_DIR / ok.old_avatar_filename
        if old_path.exists():
            old_path.unlink()

    filepath = AVATAR_DIR / ok.new_filename
    with open(filepath, "wb") as f:
        f.write(content)

    return ApiResponse(
        message="Avatar uploaded successfully",
        status=status.HTTP_200_OK,
        data=AvatarResponse(
            avatar_url=f"{ok.avatar_url}?t={uuid.uuid4().hex[:8]}"
        ),
    )
