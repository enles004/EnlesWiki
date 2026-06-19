from abc import ABC, abstractmethod


class Graph(ABC):
    @abstractmethod
    async def add_node(self, node_id: str, label: str, properties: dict) -> None:
        pass

    @abstractmethod
    async def add_relationship(
        self, from_id: str, to_id: str, rel_type: str, properties: dict = None
    ) -> None:
        pass

    @abstractmethod
    async def query(self, cypher: str, parameters: dict = None) -> list[dict]:
        pass

    @abstractmethod
    async def delete_project(self, project_id: str) -> None:
        pass
