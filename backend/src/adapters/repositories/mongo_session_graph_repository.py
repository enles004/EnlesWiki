from typing import Dict, List
from motor.motor_asyncio import AsyncIOMotorDatabase

from libs.datetime import get_now


class MongoSessionGraphRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db["session_graphs"]

    def _edge_key(self, edge: dict) -> str:
        return f"{edge['source']}_{edge['target']}_{edge['type']}"

    async def upsert_graph(
        self, session_id: str, nodes: List[dict], edges: List[dict]
    ) -> None:
        existing = await self.collection.find_one({"session_id": session_id})

        node_updates = {}
        for n in nodes:
            node_updates[f"nodes.{n['id']}"] = n

        edge_updates = {}
        for e in edges:
            edge_updates[f"edges.{self._edge_key(e)}"] = e

        if existing is None:
            doc: Dict = {
                "session_id": session_id,
                "nodes": {n["id"]: n for n in nodes},
                "edges": {self._edge_key(e): e for e in edges},
                "updated_at": get_now(),
            }
            await self.collection.insert_one(doc)
        else:
            await self.collection.update_one(
                {"session_id": session_id},
                {
                    "$set": {
                        **node_updates,
                        **edge_updates,
                        "updated_at": get_now(),
                    }
                },
            )

    async def delete_by_session_ids(self, session_ids: list[str]) -> None:
        if session_ids:
            await self.collection.delete_many(
                {"session_id": {"$in": session_ids}}
            )

    async def get_graph(self, session_id: str) -> Dict:
        doc = await self.collection.find_one({"session_id": session_id})
        if not doc:
            return {"nodes": [], "edges": []}
        return {
            "nodes": list(doc.get("nodes", {}).values()),
            "edges": list(doc.get("edges", {}).values()),
        }
