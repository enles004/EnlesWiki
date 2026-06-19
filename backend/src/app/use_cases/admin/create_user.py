from dataclasses import dataclass
from typing import Any

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork
from src.domain.sql_models import User
from src.adapters.services.auth_service import AuthService


@dataclass
class CreateUserCommand:
    username: str
    email: str
    password: str
    role: str


@dataclass
class CreateUserResult:
    id: str
    username: str
    email: str
    active: bool
    role: str
    created_at: str
    updated_at: str


class CreateUserUseCase:
    def __init__(self, unit_of_work: UnitOfWork, auth_service: AuthService):
        self.unit_of_work = unit_of_work
        self.auth_service = auth_service

    async def execute(self, command: CreateUserCommand) -> Result[CreateUserResult, Error]:
        async with self.unit_of_work as uow:
            # Check existing
            existing_email = await uow.user_repository.find_by_email(command.email)
            if existing_email:
                return Return.err(
                    Error(
                        code="email_already_exists",
                        message="Email already exists",
                    )
                )

            # Hash password
            hashed_pw = await self.auth_service.hash_password(command.password)

            new_user = User(
                username=command.username,
                email=command.email,
                hashed_password=hashed_pw,
                role=command.role,
                active=True,
            )

            await uow.user_repository.create(new_user)
            await uow.commit()

            return Return.ok(
                CreateUserResult(
                    id=new_user.id,
                    username=new_user.username,
                    email=new_user.email,
                    active=new_user.active,
                    role=new_user.role,
                    created_at=str(new_user.created_at),
                    updated_at=str(new_user.updated_at),
                )
            )
