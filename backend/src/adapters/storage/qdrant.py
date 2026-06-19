from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import Filter

from config import QdrantConfig
from src.app.enles_wiki.vector import Vector


class QdrantStorage(Vector):
    def __init__(self, config: QdrantConfig):
        self.config = config
        self.vector_dimension = config.vector_dimension
        self._client: AsyncQdrantClient | None = None
        if config.api_key:
            self._client = AsyncQdrantClient(url=config.host, api_key=config.api_key, check_compatibility=False)
        else:
            self._client = AsyncQdrantClient(host=config.host, port=config.port, check_compatibility=False)

    async def ensure_collection(self, collection_name: str, dimension: int) -> None:
        from qdrant_client.http.models import Distance, VectorParams

        if not await self._client.collection_exists(collection_name):
            await self._client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=dimension, distance=Distance.COSINE),
            )

    async def upsert(
        self, collection_name: str, node_id: str, vector: list[float], metadata: dict
    ) -> None:
        from qdrant_client.http.models import PointStruct

        await self._client.upsert(
            collection_name=collection_name,
            points=[PointStruct(id=node_id, vector=vector, payload=metadata)],
        )

    async def upsert_batch(
        self,
        collection_name: str,
        points: list[tuple[str, list[float], dict]],
        chunk_size: int = 100,
    ) -> None:
        from qdrant_client.http.models import PointStruct

        if not points:
            return

        point_structs = [
            PointStruct(id=pid, vector=vector, payload=metadata)
            for pid, vector, metadata in points
        ]

        for i in range(0, len(point_structs), chunk_size):
            await self._client.upsert(
                collection_name=collection_name,
                points=point_structs[i : i + chunk_size],
            )

    async def search(
        self,
        collection_name: str,
        query_vector: list[float],
        limit: int = 5,
        query_filter: Filter | None = None,
    ) -> list[dict]:
        response = await self._client.query_points(
            collection_name=collection_name,
            query=query_vector,
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
        )
        return [
            {"id": hit.id, "score": hit.score, "metadata": hit.payload}
            for hit in response.points
        ]

    async def delete_collection(self, collection_name: str) -> None:
        if await self._client.collection_exists(collection_name):
            await self._client.delete_collection(collection_name=collection_name)

    async def delete_by_point_ids(
        self, collection_name: str, point_ids: list[str]
    ) -> None:
        if not point_ids:
            return
        if not await self._client.collection_exists(collection_name):
            return

        from qdrant_client.http.models import PointIdsList

        await self._client.delete(
            collection_name=collection_name,
            points_selector=PointIdsList(points=point_ids),
        )

    async def recommend(
        self, collection_name: str, positive_ids: list[str], limit: int = 5
    ) -> list[dict]:
        from qdrant_client.http.models import RecommendQuery, RecommendInput

        response = await self._client.query_points(
            collection_name=collection_name,
            query=RecommendQuery(recommend=RecommendInput(positive=positive_ids)),
            limit=limit,
        )
        return [
            {"id": hit.id, "score": hit.score, "metadata": hit.payload}
            for hit in response.points
        ]

    async def get_vectors(
        self, collection_name: str, node_ids: list[str]
    ) -> dict[str, list[float]]:
        if not node_ids:
            return {}

        if not await self._client.collection_exists(collection_name):
            return {}

        try:
            from qdrant_client.http.models import Filter, FieldCondition, MatchAny

            points, _ = await self._client.scroll(
                collection_name=collection_name,
                scroll_filter=Filter(
                    must=[
                        FieldCondition(
                            key="original_id",
                            match=MatchAny(any=node_ids),
                        )
                    ]
                ),
                limit=len(node_ids),
                with_vectors=True,
                with_payload=["original_id"],
            )

            result = {}
            for point in points:
                payload = point.payload or {}
                original_id = payload.get("original_id", str(point.id))
                if point.vector is not None:
                    result[original_id] = point.vector
            return result
        except Exception:
            return {}

    async def get_all(self, collection_name: str) -> list[dict]:
        from qdrant_client.http.models import Filter

        if not await self._client.collection_exists(collection_name):
            return []

        points, _ = await self._client.scroll(
            collection_name=collection_name,
            limit=10000,
            with_payload=True,
            with_vectors=False,
        )
        return [{"id": point.id, "metadata": point.payload} for point in points]

    async def delete_files(
        self, collection_name: str, project_id: str, file_paths: list[str]
    ) -> None:
        from qdrant_client.http.models import (
            Filter,
            FieldCondition,
            MatchValue,
            MatchAny,
        )

        await self._client.delete(
            collection_name=collection_name,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="project_id", match=MatchValue(value=project_id)
                    ),
                    FieldCondition(key="file_path", match=MatchAny(any=file_paths)),
                ]
            ),
        )
