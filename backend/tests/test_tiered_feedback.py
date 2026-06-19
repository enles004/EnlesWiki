import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import AsyncMock, MagicMock, patch

from src.app.use_cases.chat.submit_feedback import (
    SubmitFeedbackUseCase,
    SubmitFeedbackCommand,
)

import pytest


def _make_uow(has_access=True, has_feedback_repo=True):
    uow_ctx = MagicMock()

    repo_repo = MagicMock()
    repo_repo.validate_user_access = AsyncMock(return_value=has_access)

    uow_ctx.repo_repository = repo_repo

    if has_feedback_repo:
        feedback_repo = MagicMock()
        feedback_repo.add = AsyncMock()
        uow_ctx.feedback_repository = feedback_repo
    else:
        uow_ctx.feedback_repository = None

    uow_mock = MagicMock()
    uow_mock.__aenter__ = AsyncMock(return_value=uow_ctx)
    uow_mock.__aexit__ = AsyncMock(return_value=None)
    return uow_mock


@pytest.mark.anyio
async def test_submit_upvote_succeeds():
    uow = _make_uow()
    uc = SubmitFeedbackUseCase(uow)
    cmd = SubmitFeedbackCommand(
        user_id="u1", repo_id="r1", query="q", answer="a", feedback="upvote"
    )
    result = await uc.execute(cmd)
    assert result.is_ok()
    assert result.ok_value.feedback == "upvote"
    assert result.ok_value.correction_generated is False


@pytest.mark.anyio
async def test_submit_downvote_triggers_correction():
    uow = _make_uow()
    uc = SubmitFeedbackUseCase(uow)
    cmd = SubmitFeedbackCommand(
        user_id="u1", repo_id="r1", query="q", answer="a", feedback="downvote"
    )
    with patch(
        "src.adapters.services.workers.celery.task_queues.learning_task_queue.generate_correction_task"
    ) as mock_task:
        result = await uc.execute(cmd)
    assert result.is_ok()
    assert result.ok_value.correction_generated is True


@pytest.mark.anyio
async def test_user_correction_triggers_generation():
    uow = _make_uow()
    uc = SubmitFeedbackUseCase(uow)
    cmd = SubmitFeedbackCommand(
        user_id="u1",
        repo_id="r1",
        query="q",
        answer="wrong",
        feedback="downvote",
        correction="correct answer here",
    )
    with patch(
        "src.adapters.services.workers.celery.task_queues.learning_task_queue.generate_correction_task"
    ) as mock_task:
        result = await uc.execute(cmd)
    assert result.is_ok()
    assert result.ok_value.correction_generated is True


@pytest.mark.anyio
async def test_invalid_feedback_type_rejected():
    uow = _make_uow()
    uc = SubmitFeedbackUseCase(uow)
    cmd = SubmitFeedbackCommand(
        user_id="u1", repo_id="r1", query="q", answer="a", feedback="invalid"
    )
    result = await uc.execute(cmd)
    assert result.is_err()
    assert result.err_value.code == "invalid_feedback_type"


@pytest.mark.anyio
async def test_access_denied():
    uow = _make_uow(has_access=False)
    uc = SubmitFeedbackUseCase(uow)
    cmd = SubmitFeedbackCommand(
        user_id="u1", repo_id="r1", query="q", answer="a", feedback="upvote"
    )
    result = await uc.execute(cmd)
    assert result.is_err()
    assert result.err_value.code == "repo_access_denied"
