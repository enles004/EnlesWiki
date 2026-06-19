import csv
import io
from typing import Any
from dataclasses import dataclass

from sqlalchemy import select, desc
from src.domain.sql_models import Repo, User, LLMUsageLog
from libs.result import Result, Return
from src.app.services.unit_of_work import UnitOfWork


class ExportReposCSVUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self) -> Result[Any, Any]:
        async def _generator():
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["ID", "Name", "Status", "Total Files", "Processed Files", "Progress", "Created At"])
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)

            async with self.unit_of_work as uow:
                stmt = select(
                    Repo.id, Repo.name, Repo.status, Repo.total_files,
                    Repo.processed_files, Repo.progress, Repo.created_at,
                ).order_by(desc(Repo.created_at)).execution_options(yield_per=100)
                result = await uow.session.stream(stmt)
                async for row in result:
                    writer.writerow(row)
                    yield output.getvalue()
                    output.seek(0)
                    output.truncate(0)

        return Return.ok(_generator())


class ExportUsersCSVUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self) -> Result[Any, Any]:
        async def _generator():
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["ID", "Username", "Email", "Role", "Active", "Created At"])
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)

            async with self.unit_of_work as uow:
                stmt = select(
                    User.id, User.username, User.email, User.role,
                    User.active, User.created_at,
                ).order_by(desc(User.created_at)).execution_options(yield_per=100)
                result = await uow.session.stream(stmt)
                async for row in result:
                    writer.writerow(row)
                    yield output.getvalue()
                    output.seek(0)
                    output.truncate(0)

        return Return.ok(_generator())


@dataclass
class ExportLLMUsageCommand:
    date_from: str | None = None
    date_to: str | None = None


class ExportLLMUsageCSVUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: ExportLLMUsageCommand) -> Result[Any, Any]:
        async def _generator():
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                "ID", "User ID", "Repo ID", "Purpose", "Model", "Provider",
                "Prompt Tokens", "Completion Tokens", "Total Tokens", "Cost", "Date",
            ])
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)

            stmt = select(
                LLMUsageLog.id, LLMUsageLog.user_id, LLMUsageLog.repo_id,
                LLMUsageLog.purpose, LLMUsageLog.model, LLMUsageLog.provider,
                LLMUsageLog.prompt_tokens, LLMUsageLog.completion_tokens,
                LLMUsageLog.total_tokens, LLMUsageLog.estimated_cost,
                LLMUsageLog.created_at,
            )
            if command.date_from:
                stmt = stmt.where(LLMUsageLog.created_at >= command.date_from)
            if command.date_to:
                stmt = stmt.where(LLMUsageLog.created_at <= command.date_to)
            stmt = stmt.order_by(desc(LLMUsageLog.created_at)).execution_options(yield_per=100)

            async with self.unit_of_work as uow:
                result = await uow.session.stream(stmt)
                async for row in result:
                    writer.writerow(row)
                    yield output.getvalue()
                    output.seek(0)
                    output.truncate(0)

        return Return.ok(_generator())
