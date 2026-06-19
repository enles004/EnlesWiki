from datetime import datetime

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio.session import AsyncSession

from src.app.repositories.llm_usage_repository import (
    LLMUsageRepository as LLMUsageRepositoryInterface,
)
from src.domain.sql_models import LLMUsageLog, Repo, User


class LLMUsageRepository(LLMUsageRepositoryInterface):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, log: LLMUsageLog) -> None:
        self.session.add(log)

    async def find_by_id(self, log_id: str) -> LLMUsageLog | None:
        result = await self.session.execute(
            select(LLMUsageLog).where(LLMUsageLog.id == log_id)
        )
        return result.scalars().first()

    async def find_all(
        self,
        page: int = 1,
        page_size: int = 20,
        purpose: str | None = None,
        user_id: str | None = None,
        repo_id: str | None = None,
        from_date: str | None = None,
        to_date: str | None = None,
    ) -> tuple[list[LLMUsageLog], int]:
        query = select(LLMUsageLog)
        count_query = select(func.count(LLMUsageLog.id))
        conditions = []
        if purpose:
            conditions.append(LLMUsageLog.purpose == purpose)
        if user_id:
            conditions.append(LLMUsageLog.user_id == user_id)
        if repo_id:
            conditions.append(LLMUsageLog.repo_id == repo_id)
        if from_date:
            conditions.append(LLMUsageLog.created_at >= datetime.fromisoformat(from_date))
        if to_date:
            conditions.append(LLMUsageLog.created_at <= datetime.fromisoformat(to_date))
        if conditions:
            query = query.where(and_(*conditions))
            count_query = count_query.where(and_(*conditions))
        query = query.order_by(LLMUsageLog.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.session.execute(query)
        total_result = await self.session.execute(count_query)
        return list(result.scalars().all()), total_result.scalar() or 0

    async def get_total_stats(
        self,
        from_date: str | None = None,
        to_date: str | None = None,
        repo_id: str | None = None,
    ) -> dict:
        conditions = []
        if from_date:
            conditions.append(LLMUsageLog.created_at >= datetime.fromisoformat(from_date))
        if to_date:
            conditions.append(LLMUsageLog.created_at <= datetime.fromisoformat(to_date))
        if repo_id:
            conditions.append(LLMUsageLog.repo_id == repo_id)
        base_condition = and_(*conditions) if conditions else True

        total = await self.session.execute(
            select(
                func.coalesce(func.sum(LLMUsageLog.total_tokens), 0),
                func.coalesce(func.sum(LLMUsageLog.estimated_cost), 0.0),
                func.count(LLMUsageLog.id),
            ).where(base_condition)
        )
        total_row = total.one()
        total_tokens = int(total_row[0])
        total_cost = float(total_row[1])
        total_calls = int(total_row[2])

        by_purpose_rows = await self.session.execute(
            select(
                LLMUsageLog.purpose,
                func.count(LLMUsageLog.id),
                func.coalesce(func.sum(LLMUsageLog.total_tokens), 0),
                func.coalesce(func.sum(LLMUsageLog.estimated_cost), 0.0),
            )
            .where(base_condition)
            .group_by(LLMUsageLog.purpose)
        )
        by_purpose = {}
        for row in by_purpose_rows:
            by_purpose[row[0]] = {
                "calls": int(row[1]),
                "total_tokens": int(row[2]),
                "estimated_cost": float(row[3]),
            }

        return {
            "total_tokens": total_tokens,
            "total_cost": total_cost,
            "total_calls": total_calls,
            "by_purpose": by_purpose,
        }

    async def get_by_purpose(
        self, purpose: str, from_date: str | None = None, to_date: str | None = None
    ) -> list[LLMUsageLog]:
        query = select(LLMUsageLog).where(LLMUsageLog.purpose == purpose)
        if from_date:
            query = query.where(LLMUsageLog.created_at >= datetime.fromisoformat(from_date))
        if to_date:
            query = query.where(LLMUsageLog.created_at <= datetime.fromisoformat(to_date))
        query = query.order_by(LLMUsageLog.created_at.desc())
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_breakdown(
        self, group_by: list[str], since: datetime, limit: int = 20
    ) -> list[dict]:
        """
        Aggregate usage logs grouped by user/repo/purpose/model dimensions.

        Joins users/repos for display names; includes raw ids so the
        frontend can build deep-links.
        """
        valid_dimensions = {"user", "repo", "purpose", "model"}
        if not any(key in valid_dimensions for key in group_by):
            return []

        select_cols = []
        group_cols = []

        for key in group_by:
            if key == "user":
                name_col = func.coalesce(User.username, LLMUsageLog.user_id)
                select_cols += [name_col.label("user"), LLMUsageLog.user_id.label("user_id")]
                group_cols += [name_col, LLMUsageLog.user_id]
            elif key == "repo":
                name_col = func.coalesce(Repo.name, LLMUsageLog.repo_id)
                select_cols += [name_col.label("repo"), LLMUsageLog.repo_id.label("repo_id")]
                group_cols += [name_col, LLMUsageLog.repo_id]
            elif key == "purpose":
                select_cols.append(LLMUsageLog.purpose.label("purpose"))
                group_cols.append(LLMUsageLog.purpose)
            elif key == "model":
                select_cols.append(LLMUsageLog.model.label("model"))
                group_cols.append(LLMUsageLog.model)

        query = (
            select(
                *select_cols,
                func.count(LLMUsageLog.id).label("calls"),
                func.coalesce(func.sum(LLMUsageLog.total_tokens), 0).label("total_tokens"),
                func.coalesce(func.sum(LLMUsageLog.estimated_cost), 0.0).label("estimated_cost"),
            )
            .where(LLMUsageLog.created_at >= since)
        )
        if "user" in group_by:
            query = query.outerjoin(User, User.id == LLMUsageLog.user_id)
        if "repo" in group_by:
            query = query.outerjoin(Repo, Repo.id == LLMUsageLog.repo_id)

        query = (
            query.group_by(*group_cols)
            .order_by(func.sum(LLMUsageLog.estimated_cost).desc())
            .limit(limit)
        )
        result = await self.session.execute(query)
        return [dict(row._mapping) for row in result.all()]

    async def get_daily_series(self, since: datetime) -> list[dict]:
        """Per-day cost/calls/tokens aggregation for the timeline chart."""
        day = func.date(LLMUsageLog.created_at).label("date")
        result = await self.session.execute(
            select(
                day,
                func.coalesce(func.sum(LLMUsageLog.estimated_cost), 0.0).label("cost"),
                func.count(LLMUsageLog.id).label("calls"),
                func.coalesce(func.sum(LLMUsageLog.total_tokens), 0).label("tokens"),
            )
            .where(LLMUsageLog.created_at >= since)
            .group_by(day)
            .order_by(day)
        )
        return [
            {"date": str(r.date), "cost": float(r.cost), "calls": int(r.calls), "tokens": int(r.tokens)}
            for r in result.all()
        ]
