import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.domain.feedback_models import (
    FeedbackRecord,
    CorrectionRecord,
    LLMEvalResult,
    UserFeedbackData,
)


def test_feedback_record_defaults():
    record = FeedbackRecord(id="test-1")
    assert record.needs_correction is False
    assert record.correction_status == "pending"
    assert record.llm_eval is None
    assert record.user_feedback is None


def test_feedback_record_with_llm_eval():
    eval_result = LLMEvalResult(
        faithfulness=0.3, relevance=0.5, completeness=0.4, composite_score=0.4
    )
    record = FeedbackRecord(
        id="test-2",
        query="How does auth work?",
        answer="Auth uses JWT tokens...",
        llm_eval=eval_result,
        needs_correction=True,
    )
    assert record.llm_eval.composite_score == 0.4
    assert record.needs_correction is True


def test_feedback_record_with_user_correction():
    user_fb = UserFeedbackData(
        vote="downvote",
        text="Missing the refresh token flow",
        correction="Auth uses JWT for access tokens and refresh tokens stored in httpOnly cookies...",
    )
    record = FeedbackRecord(
        id="test-3",
        user_feedback=user_fb,
        needs_correction=True,
        correction_status="verified",
    )
    assert record.user_feedback.vote == "downvote"
    assert record.user_feedback.correction is not None


def test_correction_record_defaults():
    record = CorrectionRecord(id="corr-1", original_query="test")
    assert record.confidence == 0.0
    assert record.verified is False
    assert record.usage_count == 0


def test_correction_record_serialization():
    record = CorrectionRecord(
        id="corr-2",
        feedback_id="fb-1",
        repo_id="repo-1",
        query_embedding=[0.1, 0.2, 0.3],
        original_query="How does caching work?",
        failed_answer="Caching is not implemented",
        error_analysis="Retrieval missed the RedisCache class",
        correct_answer="Caching uses RedisCache with TTL of 300s",
        failure_type="missing_context",
        source="llm_judge",
        confidence=0.7,
    )
    data = record.model_dump()
    restored = CorrectionRecord(**data)
    assert restored.query_embedding == [0.1, 0.2, 0.3]
    assert restored.failure_type == "missing_context"
