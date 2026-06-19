import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from libs.result import Return
from src.app.use_cases.notifications.create_notification import (
    CreateNotificationUseCase,
    CreateNotificationCommand,
)


def _make_user(user_id: str, email: str, username: str = "user", active: bool = True):
    user = MagicMock()
    user.id = user_id
    user.email = email
    user.username = username
    user.active = active
    return user


def _make_uow(user_by_id=None, active_users=None):
    uow = MagicMock()
    uow.notification_repository.create = AsyncMock()
    uow.user_repository.find_by_id = AsyncMock(return_value=Return.ok(user_by_id))
    uow.user_repository.find_all_active = AsyncMock(return_value=active_users or [])

    ctx = MagicMock()
    ctx.__aenter__ = AsyncMock(return_value=uow)
    ctx.__aexit__ = AsyncMock(return_value=False)
    return ctx, uow


def _make_redis():
    redis = MagicMock()
    redis.publish = AsyncMock()
    return redis


def test_targeted_notification_queues_single_email():
    user = _make_user("u1", "u1@example.com", "alice")
    ctx, uow = _make_uow(user_by_id=user)
    redis = _make_redis()

    with patch(
        "src.app.use_cases.notifications.create_notification.send_notification_email_task"
    ) as task:
        use_case = CreateNotificationUseCase(ctx, redis)
        result = asyncio.run(use_case.execute(CreateNotificationCommand(
            title="Hello", body="World", type="admin", user_id="u1",
        )))

    assert result.is_ok()
    assert result.ok_value.emails_queued == 1
    task.delay.assert_called_once_with(
        email="u1@example.com",
        username="alice",
        title="Hello",
        body="World",
        notification_type="admin",
        template="classic",
    )
    uow.user_repository.find_all_active.assert_not_called()
    # SSE goes to the user-specific channel
    channel = redis.publish.call_args.args[0]
    assert channel == "notifications:user:u1"


def test_broadcast_notification_fans_out_to_active_users():
    users = [_make_user(f"u{i}", f"u{i}@example.com") for i in range(3)]
    ctx, uow = _make_uow(active_users=users)
    redis = _make_redis()

    with patch(
        "src.app.use_cases.notifications.create_notification.send_notification_email_task"
    ) as task:
        use_case = CreateNotificationUseCase(ctx, redis)
        result = asyncio.run(use_case.execute(CreateNotificationCommand(
            title="Release", body="v2 is out", type="system",
        )))

    assert result.is_ok()
    assert result.ok_value.emails_queued == 3
    assert task.delay.call_count == 3
    uow.user_repository.find_by_id.assert_not_called()
    channel = redis.publish.call_args.args[0]
    assert channel == "notifications:broadcast"


def test_selected_template_is_passed_to_email_task():
    user = _make_user("u1", "u1@example.com")
    ctx, _ = _make_uow(user_by_id=user)
    redis = _make_redis()

    with patch(
        "src.app.use_cases.notifications.create_notification.send_notification_email_task"
    ) as task:
        use_case = CreateNotificationUseCase(ctx, redis)
        result = asyncio.run(
            use_case.execute(
                CreateNotificationCommand(
                    title="Maintenance",
                    body="Downtime tonight",
                    user_id="u1",
                    template="alert",
                )
            )
        )

    assert result.is_ok()
    assert task.delay.call_args.kwargs["template"] == "alert"


def test_email_failure_does_not_fail_notification():
    user = _make_user("u1", "u1@example.com")
    ctx, _ = _make_uow(user_by_id=user)
    redis = _make_redis()

    with patch(
        "src.app.use_cases.notifications.create_notification.send_notification_email_task"
    ) as task:
        task.delay.side_effect = RuntimeError("broker down")
        use_case = CreateNotificationUseCase(ctx, redis)
        result = asyncio.run(use_case.execute(CreateNotificationCommand(
            title="Hello", body="", user_id="u1",
        )))

    assert result.is_ok()
    assert result.ok_value.emails_queued == 0
    redis.publish.assert_called_once()
