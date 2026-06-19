from abc import ABC, abstractmethod


class Vector(ABC):
    @abstractmethod
    async def upsert(
        self, collection_name: str, node_id: str, vector: list[float], metadata: dict
    ) -> None:
        pass

    @abstractmethod
    async def search(
        self, collection_name: str, query_vector: list[float], limit: int = 5
    ) -> list[dict]:
        pass

    @abstractmethod
    async def ensure_collection(self, collection_name: str, dimension: int) -> None:
        pass

    @abstractmethod
    async def delete_collection(self, collection_name: str) -> None:
        pass

    @abstractmethod
    async def recommend(
        self, collection_name: str, positive_ids: list[str], limit: int = 5
    ) -> list[dict]:
        pass

    @abstractmethod
    async def get_vectors(
        self, collection_name: str, node_ids: list[str]
    ) -> dict[str, list[float]]:
        pass

    @abstractmethod
    async def get_all(self, collection_name: str) -> list[dict]:
        pass
