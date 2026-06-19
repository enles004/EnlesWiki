import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import AsyncMock, MagicMock

from libs.result import Return, Error
from src.adapters.enles_wiki.services.correction_bank.correction_bank_service import (
    CorrectionBankService,
)
from src.domain.feedback_models import CorrectionRecord

import pytest


def _make_embedding_provider():
    provider = MagicMock()
    provider.embed_query = AsyncMock(return_value=Return.ok([0.1, 0.2, 0.3]))
    return provider


def _make_evaluator(correction_data=None):
    evaluator = MagicMock()
    evaluator.generate_correction = AsyncMock(return_value=correction_data)
    return evaluator


def _make_correction_repo():
    repo = MagicMock()
    repo.add = AsyncMock()
    repo.search_similar = AsyncMock(return_value=[])
    repo.increment_usage = AsyncMock()
    return repo


@pytest.mark.anyio
async def test_generate_and_store_with_user_correction():
    repo = _make_correction_repo()
    provider = _make_embedding_provider()
    evaluator = _make_evaluator()

    service = CorrectionBankService(repo, provider, evaluator)
    result = await service.generate_and_store(
        feedback_record_id="fb-1",
        query="How does auth work?",
        failed_answer="Auth uses JWT",
        context=[{"content": "code"}],
        issues=["incomplete"],
        user_correction="Auth uses JWT + refresh tokens in cookies",
        repo_id="repo-1",
    )
    assert result.is_ok()
    record = result.ok_value
    assert record.verified is True
    assert record.confidence == 0.9
    assert record.correct_answer == "Auth uses JWT + refresh tokens in cookies"
    repo.add.assert_called_once()


@pytest.mark.anyio
async def test_generate_and_store_with_llm_correction():
    repo = _make_correction_repo()
    provider = _make_embedding_provider()
    correction_data = {
        "correct_answer": "Auth uses JWT + refresh tokens",
        "error_analysis": "Missed refresh token flow",
        "failure_type": "incomplete",
        "retrieval_gaps": ["refresh_token_handler"],
    }
    evaluator = _make_evaluator(correction_data)

    service = CorrectionBankService(repo, provider, evaluator)
    result = await service.generate_and_store(
        feedback_record_id="fb-2",
        query="How does caching work?",
        failed_answer="No caching",
        context=[{"content": "Redis code"}],
        issues=["missing_context"],
        repo_id="repo-2",
    )
    assert result.is_ok()
    record = result.ok_value
    assert record.verified is False
    assert record.confidence == 0.5
    assert record.failure_type == "incomplete"


@pytest.mark.anyio
async def test_find_similar_corrections():
    similar = [
        CorrectionRecord(
            id="c1",
            original_query="auth?",
            error_analysis="missed refresh",
            correct_answer="use refresh tokens",
        ),
    ]
    repo = _make_correction_repo()
    repo.search_similar = AsyncMock(return_value=similar)
    provider = _make_embedding_provider()
    evaluator = _make_evaluator()

    service = CorrectionBankService(repo, provider, evaluator)
    results = await service.find_similar_corrections("How does auth work?")
    assert len(results) == 1
    assert results[0].id == "c1"
    repo.increment_usage.assert_called_once_with("c1")


@pytest.mark.anyio
async def test_format_corrections_as_context():
    corrections = [
        CorrectionRecord(
            id="c1",
            original_query="How does auth work?",
            error_analysis="Missed refresh token flow",
            correct_answer="Use JWT + refresh tokens",
        ),
    ]
    repo = _make_correction_repo()
    provider = _make_embedding_provider()
    evaluator = _make_evaluator()

    service = CorrectionBankService(repo, provider, evaluator)
    text = await service.format_corrections_as_context(corrections)
    assert "Previously, similar queries" in text
    assert "auth work" in text
    assert "refresh token" in text


@pytest.mark.anyio
async def test_format_empty_corrections():
    repo = _make_correction_repo()
    provider = _make_embedding_provider()
    evaluator = _make_evaluator()

    service = CorrectionBankService(repo, provider, evaluator)
    text = await service.format_corrections_as_context([])
    assert text == ""


def test_correction_bank_wiring_evaluator_can_generate_corrections():
    """Regression: get_correction_bank() once injected the scoring-only
    RAGASFeedbackEvaluator, so every learning.generate_correction task died
    with AttributeError('generate_correction'). The wired evaluator must
    actually implement correction generation."""
    from src.dependencies import get_correction_bank

    bank = get_correction_bank()
    assert callable(getattr(bank._evaluator, "generate_correction", None))
