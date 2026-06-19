import logging
from dataclasses import dataclass
from typing import Dict, Any, Optional

from libs.result import Result, Error, Return

logger = logging.getLogger(__name__)


@dataclass
class GetUserMeCommand:
    user_id: str


@dataclass
class GetUserMeResult:
    user: Dict[str, Any]
    has_github_linked: bool
    github_username: Optional[str] = None
    github_email: Optional[str] = None
    avatar_url: Optional[str] = None


class GetUserMeUseCase:
    def __init__(self, unit_of_work):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: GetUserMeCommand
    ) -> Result[GetUserMeResult, Error]:
        logger.info(f"Received GetUserMeCommand: user_id='{command.user_id}'")

        async with self.unit_of_work as uow:
            # Get user from repository
            user_result = await uow.user_repository.find_by_id(command.user_id)

            if user_result.is_err():
                return user_result

            user = user_result.ok_value
            if not user:
                return Return.err(
                    Error(
                        code="user_not_found",
                        message="User not found",
                        reason=f"User with id '{command.user_id}' was not found in database",
                    )
                )

            # Check for linked GitHub account
            github_result = await uow.user_github_repository.find_by_user_id(
                command.user_id
            )
            has_github_linked = False
            github_username = None
            github_email = None

            if not github_result.is_err() and github_result.ok_value is not None:
                has_github_linked = True
                github_username = github_result.ok_value.github_username
                github_email = github_result.ok_value.github_email

            return Return.ok(
                GetUserMeResult(
                    user={
                        "id": user.id,
                        "username": user.username,
                        "email": user.email,
                        "active": user.active,
                        "role": user.role,
                        "created_at": user.created_at.isoformat(),
                        "updated_at": user.updated_at.isoformat(),
                    },
                    has_github_linked=has_github_linked,
                    github_username=github_username,
                    github_email=github_email,
                    avatar_url=getattr(user, "avatar_url", None),
                )
            )
