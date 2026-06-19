import pytest
from pydantic import ValidationError


class TestDiagramEntry:
    def test_valid_construction(self):
        from src.app.enles_wiki.agents.team.schemas import DiagramEntry

        entry = DiagramEntry(type="class_diagram")
        assert entry.type == "class_diagram"
        assert entry.mermaid_code == ""
        assert entry.diagram_type == "mermaid"
        assert entry.caption == ""
        assert entry.linked_nodes == []

    def test_full_construction(self):
        from src.app.enles_wiki.agents.team.schemas import DiagramEntry

        entry = DiagramEntry(
            type="flowchart",
            mermaid_code="graph TD",
            diagram_type="mermaid",
            caption="Flow",
            linked_nodes=["node_a"],
        )
        assert entry.mermaid_code == "graph TD"
        assert entry.caption == "Flow"
        assert entry.linked_nodes == ["node_a"]

    def test_missing_required_type(self):
        from src.app.enles_wiki.agents.team.schemas import DiagramEntry

        with pytest.raises(ValidationError):
            DiagramEntry()


class TestZedOutput:
    def test_defaults(self):
        from src.app.enles_wiki.agents.team.schemas import ZedOutput

        out = ZedOutput()
        assert out.snippets == []
        assert out.queries == []

    def test_with_data(self):
        from src.app.enles_wiki.agents.team.schemas import ZedOutput

        out = ZedOutput(snippets=[{"file": "a.py"}], queries=["search me"])
        assert len(out.snippets) == 1
        assert out.queries == ["search me"]


class TestGnarOutput:
    def test_defaults(self):
        from src.app.enles_wiki.agents.team.schemas import GnarOutput

        out = GnarOutput()
        assert out.graph_context == {}
        assert out.call_chains == []
        assert out.modules == []
        assert out.snippets == []

    def test_with_data(self):
        from src.app.enles_wiki.agents.team.schemas import GnarOutput

        out = GnarOutput(
            graph_context={"nodes": [1, 2]},
            call_chains=[["a", "b"]],
            modules=[{"name": "mod"}],
            snippets=[{"file": "x.py"}],
        )
        assert out.graph_context["nodes"] == [1, 2]
        assert out.call_chains == [["a", "b"]]


class TestTrisOutput:
    def test_defaults(self):
        from src.app.enles_wiki.agents.team.schemas import TrisOutput

        out = TrisOutput()
        assert out.wiki_summary is None
        assert out.doc_chunks == []

    def test_with_summary(self):
        from src.app.enles_wiki.agents.team.schemas import TrisOutput

        out = TrisOutput(wiki_summary="Some summary", doc_chunks=[{"text": "chunk"}])
        assert out.wiki_summary == "Some summary"


class TestSettOutput:
    def test_defaults(self):
        from src.app.enles_wiki.agents.team.schemas import SettOutput

        out = SettOutput()
        assert out.review == ""
        assert out.quality_score == 0.0
        assert out.issues == []
        assert out.patterns == []
        assert out.recommendations == []
        assert out.missing_agents == []
        assert out.replan_hint is None

    def test_with_data(self):
        from src.app.enles_wiki.agents.team.schemas import SettOutput

        out = SettOutput(
            review="Good",
            quality_score=7.5,
            issues=["missing tests"],
            patterns=["singleton"],
            recommendations=["add tests"],
            missing_agents=["Zed"],
            replan_hint="Need more context",
        )
        assert out.quality_score == 7.5
        assert out.issues == ["missing tests"]
        assert out.replan_hint == "Need more context"


class TestHweiOutput:
    def test_defaults(self):
        from src.app.enles_wiki.agents.team.schemas import HweiOutput

        out = HweiOutput()
        assert out.diagrams == []

    def test_with_diagrams(self):
        from src.app.enles_wiki.agents.team.schemas import HweiOutput, DiagramEntry

        diag = DiagramEntry(type="class_diagram", caption="Classes")
        out = HweiOutput(diagrams=[diag])
        assert len(out.diagrams) == 1
        assert out.diagrams[0].caption == "Classes"


class TestShenOutput:
    def test_defaults(self):
        from src.app.enles_wiki.agents.team.schemas import ShenOutput

        out = ShenOutput()
        assert out.verified is True
        assert out.issues == []
        assert out.references == []

    def test_with_issues(self):
        from src.app.enles_wiki.agents.team.schemas import ShenOutput

        out = ShenOutput(
            verified=False, issues=["claim unsupported"], references=[{"url": "x"}]
        )
        assert out.verified is False
        assert len(out.issues) == 1


class TestAgentResultTypedOutput:
    def test_dict_output(self):
        from src.app.enles_wiki.agents.team.agent_task import AgentResult

        r = AgentResult(agent_name="Zed", output={"snippets": []})
        assert r.output == {"snippets": []}

    def test_typed_output(self):
        from src.app.enles_wiki.agents.team.agent_task import AgentResult
        from src.app.enles_wiki.agents.team.schemas import ZedOutput

        typed = ZedOutput(snippets=[{"file": "a.py"}], queries=["q"])
        r = AgentResult(agent_name="Zed", output=typed)
        assert isinstance(r.output, ZedOutput)
        assert r.output.snippets == [{"file": "a.py"}]

    def test_default_output_is_dict(self):
        from src.app.enles_wiki.agents.team.agent_task import AgentResult

        r = AgentResult(agent_name="Zed")
        assert isinstance(r.output, dict)


class TestDispatchPlanValidation:
    def test_valid_plan(self):
        from src.adapters.enles_wiki.agents.team._base.dispatch_plan import (
            DispatchPlan,
            DispatchStep,
        )

        plan = DispatchPlan(
            steps=[
                DispatchStep(step_id=1, agent_id="zed", tool="search"),
                DispatchStep(step_id=2, agent_id="gnar", tool="graph"),
            ]
        )
        errors = plan.validate_agent_ids({"zed", "gnar", "tris"})
        assert errors == []

    def test_single_invalid(self):
        from src.adapters.enles_wiki.agents.team._base.dispatch_plan import (
            DispatchPlan,
            DispatchStep,
        )

        plan = DispatchPlan(
            steps=[
                DispatchStep(step_id=1, agent_id="zed", tool="search"),
                DispatchStep(step_id=2, agent_id="unknown_agent", tool="search"),
            ]
        )
        errors = plan.validate_agent_ids({"zed", "gnar"})
        assert len(errors) == 1
        assert "unknown_agent" in errors[0]

    def test_multiple_invalid(self):
        from src.adapters.enles_wiki.agents.team._base.dispatch_plan import (
            DispatchPlan,
            DispatchStep,
        )

        plan = DispatchPlan(
            steps=[
                DispatchStep(step_id=1, agent_id="bad1", tool="search"),
                DispatchStep(step_id=2, agent_id="bad2", tool="search"),
            ]
        )
        errors = plan.validate_agent_ids({"zed"})
        assert len(errors) == 2

    def test_empty_plan(self):
        from src.adapters.enles_wiki.agents.team._base.dispatch_plan import DispatchPlan

        plan = DispatchPlan()
        errors = plan.validate_agent_ids({"zed"})
        assert errors == []
