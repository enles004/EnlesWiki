from abc import ABC, abstractmethod

from src.app.enles_wiki.agents.team.agent_task import AgentTask, AgentResult


class SubAgent(ABC):
    name: str = ""
    role: str = ""
    description: str = ""

    @abstractmethod
    async def execute(self, task: AgentTask) -> AgentResult:
        pass

    def describe(self) -> dict:
        return {
            "name": self.name,
            "role": self.role,
            "description": self.description,
        }
