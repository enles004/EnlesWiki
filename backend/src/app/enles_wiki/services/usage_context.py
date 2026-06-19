"""Ambient attribution context for LLM usage tracking.

LLM calls happen many layers below the points where user/repo identity is
known (chat route, Celery task entry). Threading user_id/repo_id through
every generator and agent signature is invasive, so entry points record
them in context variables and the cost tracker reads them back as a
fallback when a call site does not pass attribution explicitly.

Context variables propagate to asyncio tasks created after they are set,
so one ``set_usage_context`` call at the top of a request/task covers all
nested LLM calls.
"""

from contextvars import ContextVar

_usage_user_id: ContextVar[str | None] = ContextVar("usage_user_id", default=None)
_usage_repo_id: ContextVar[str | None] = ContextVar("usage_repo_id", default=None)


def set_usage_context(
    user_id: str | None = None,
    repo_id: str | None = None,
) -> None:
    """Attribute subsequent LLM usage in this async context to user/repo.

    Args:
        user_id: Acting user, when known (e.g. chat routes).
        repo_id: Repository being processed, when known (e.g. ingestion,
            wiki generation, learning tasks).
    """
    if user_id:
        _usage_user_id.set(user_id)
    if repo_id:
        _usage_repo_id.set(repo_id)


def get_usage_user_id() -> str | None:
    return _usage_user_id.get()


def get_usage_repo_id() -> str | None:
    return _usage_repo_id.get()
