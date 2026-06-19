from abc import ABC, abstractmethod
from typing import Any, TypedDict

from pydantic import BaseModel

from libs.result import Result, Error


class AgentState(BaseModel):
    status: str
    errors: list[dict]


class BaseAgent(ABC):
    def __init__(self, config: Any):
        self.config = config
        self._state: AgentState = AgentState(status="initialized", errors=[])

    @abstractmethod
    async def execute(self, **kwargs) -> Result[Any, Error]:
        """
        Thực thi workflow chính của agents.

        Args:
            **kwargs: Tham số đầu vào tùy theo từng agents

        Returns:
            Result[Any, Error]: Kết quả hoặc lỗi
        """
        pass

    def get_state(self) -> AgentState:
        """Lấy trạng thái hiện tại của agents"""
        return self._state

    @abstractmethod
    async def cleanup(self) -> Result[None, Error]:
        """Dọn dẹp resources sau khi hoàn thành"""
        pass
