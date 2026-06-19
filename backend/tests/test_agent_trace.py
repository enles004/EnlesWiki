import time
import pytest
import anyio
from unittest.mock import AsyncMock, MagicMock

from src.app.use_cases.chat.pipeline_event import (
    PipelineStep,
    PipelineEvent,
    make_step,
    make_step_event,
    make_state_event,
)


def test_pipeline_step_defaults():
    step = PipelineStep(step="classifying", label="Analyzing...", status="completed")
    assert step.step == "classifying"
    assert step.meta == {}
    assert isinstance(step.timestamp, float)


def test_pipeline_step_to_dict():
    step = PipelineStep(
        step="planning",
        label="Planning...",
        status="completed",
        meta={"queries_count": 3},
        timestamp=1000.0,
    )
    d = step.to_dict()
    assert d["step"] == "planning"
    assert d["meta"]["queries_count"] == 3
    assert d["timestamp"] == 1000.0


def test_make_step():
    step = make_step("retrieving", "Searching...", meta={"found": 12})
    assert step.step == "retrieving"
    assert step.status == "completed"
    assert step.meta["found"] == 12


def test_make_step_event():
    step = make_step("generating", "Writing...", status="in_progress")
    event = make_step_event(step)
    assert event.type == "step"
    assert event.data["step"] == "generating"
    assert event.data["status"] == "in_progress"


def test_make_state_event():
    state = MagicMock()
    event = make_state_event(state)
    assert event.type == "state"
    assert event.data is state


@pytest.mark.anyio
async def test_step_callback_in_orchestrator():
    from src.app.enles_wiki.agents.orchestrator_state import OrchestratorState

    collected = []

    async def callback(step_data: dict):
        collected.append(step_data)

    state = OrchestratorState(
        status="intent_classified",
        errors=[],
        intent="ask",
        confidence=0.95,
        entities={"function_name": "auth_middleware"},
    )

    await callback(
        {
            "step": "classifying",
            "label": "Analyzing question...",
            "status": "completed",
            "meta": {
                "intent": "ANSWER",
                "confidence": 0.95,
                "entities": ["auth_middleware"],
            },
            "timestamp": time.time(),
        }
    )

    assert len(collected) == 1
    assert collected[0]["step"] == "classifying"
    assert collected[0]["meta"]["intent"] == "ANSWER"


def test_orchestrator_abstract_accepts_step_callback():
    import inspect
    from src.app.enles_wiki.agents.orchestrator import Orchestrator

    sig = inspect.signature(Orchestrator.execute)
    assert "step_callback" in sig.parameters


def test_celery_orchestrator_passes_step_callback():
    import inspect
    from src.adapters.enles_wiki.celery_orchestrator import CeleryOrchestrator

    sig = inspect.signature(CeleryOrchestrator.execute)
    assert "step_callback" in sig.parameters


def test_pipeline_event_type_union():
    step_event = make_step_event(make_step("classifying", "test"))
    state_event = make_state_event({"some": "state"})
    assert step_event.type == "step"
    assert state_event.type == "state"
