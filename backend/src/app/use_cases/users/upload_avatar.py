import uuid
from dataclasses import dataclass
from typing import Optional

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork


@dataclass
class UploadAvatarCommand:
    """Command to update a user's avatar in the database."""

    user_id: str
    filename: str


@dataclass
class UploadAvatarResult:
    """Result containing the new avatar URL and any old avatar path to clean up."""

    new_filename: str
    avatar_url: str
    old_avatar_filename: Optional[str]


class UploadAvatarUseCase:
    """
    Validates user existence and updates the avatar_url in the database.

    File I/O (writing the new file, deleting the old one) is the caller's
    responsibility since it is an infrastructure concern.
    """

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: UploadAvatarCommand) -> Result[UploadAvatarResult, Error]:
        """
        Look up the user, generate a new avatar filename, and persist the updated URL.

        Args:
            command: UploadAvatarCommand with user_id and original filename.

        Returns:
            Result containing UploadAvatarResult with new filename, URL, and old filename.
        """
        async with self.unit_of_work as uow:
            user_result = await uow.user_repository.find_by_id(command.user_id)
            if user_result.is_err() or not user_result.ok_value:
                return Return.err(
                    Error(code="user_not_found", message="User not found")
                )

            user = user_result.ok_value

            old_avatar_filename = None
            old_avatar = getattr(user, "avatar_url", None)
            if old_avatar:
                old_avatar_filename = old_avatar.rsplit("/", 1)[-1]

            ext = (
                command.filename.rsplit(".", 1)[-1].lower()
                if command.filename and "." in command.filename
                else "jpg"
            )
            new_filename = f"{command.user_id}_{uuid.uuid4().hex[:8]}.{ext}"
            new_avatar_url = f"/static/avatars/{new_filename}"

            user.avatar_url = new_avatar_url
            await uow.user_repository.update(user)

            return Return.ok(
                UploadAvatarResult(
                    new_filename=new_filename,
                    avatar_url=new_avatar_url,
                    old_avatar_filename=old_avatar_filename,
                )
            )
