from abc import ABC, abstractmethod
from libs.result import Result, Error
from typing import Optional, Any


class Generator(ABC):
    def __init__(self, setting: Any):
        self.setting = setting

    @abstractmethod
    async def generate(
        self,
        query: str,
        language: str,
        context: Optional[str],
        name: Optional[str] = None,
    ) -> Result[Any, Error]:
        pass


