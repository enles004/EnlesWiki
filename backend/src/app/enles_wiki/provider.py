from abc import ABC, abstractmethod

from libs.result import Result, Error


class Provider(ABC):

    @abstractmethod
    async def embed_query(self, text: str) -> Result[list[float], Error]:
        pass

    @abstractmethod
    async def embed_documents(
        self, texts: list[str]
    ) -> Result[list[list[float]], Error]:
        pass

    @abstractmethod
    async def get_dimension(self) -> Result[int, Error]:
        pass
