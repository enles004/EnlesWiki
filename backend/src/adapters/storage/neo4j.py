import json
import asyncio
from collections import defaultdict

from config import Neo4jConfig
from src.app.enles_wiki.graph import Graph
from neo4j import AsyncDriver, AsyncGraphDatabase
import logging

logger = logging.getLogger(__name__)

# Suppress Neo4j driver INFO notifications (constraint already exists, etc.)
logging.getLogger("neo4j").setLevel(logging.WARNING)


class Neo4jStorage(Graph):
    def __init__(self, config: Neo4jConfig):
        self.config = config
        self._driver: AsyncDriver = AsyncGraphDatabase.driver(
            config.uri, auth=(config.username, config.password)
        )
        self._database = config.database
        self._schedule_schema_init()

    def _schedule_schema_init(self) -> None:
        try:
            asyncio.get_running_loop().create_task(self._initialize_schema())
        except RuntimeError:
            # No running loop — e.g. constructed from a sync FastAPI dependency
            # resolved in a threadpool. The unique-id constraints only matter
            # for ingestion writes, and the ingestion path always constructs
            # this storage inside an event loop, so skipping here is safe.
            logger.debug("Neo4j schema init skipped: no running event loop")

    async def _initialize_schema(self) -> None:
        # Unique-id constraints per label. Without these, MERGE on
        # `(n:Label {id: ...})` is NOT atomic across transactions, so a
        # repeated index / re-index can leave behind duplicate nodes with
        # identical id values (this is what caused the File-node fan-out).
        # Every label we ingest needs its own constraint here.
        labels = [
            "Node",
            "File",
            "MetadataFile",
            "module_summary",
            "function_definition",
            "function_declaration",
            "method_definition",
            "arrow_function",
            "class_definition",
            "class_declaration",
            "Function",
            "Method",
            "Class",
        ]
        async with self._driver.session(database=self._database) as session:
            for label in labels:
                constraint_name = f"unique_id_{label}"
                stmt = (
                    f"CREATE CONSTRAINT {constraint_name} IF NOT EXISTS "
                    f"FOR (n:`{label}`) REQUIRE n.id IS UNIQUE"
                )
                try:
                    result = await session.run(stmt)
                    await result.consume()
                except Exception as exc:
                    logger.error(
                        f"Failed to create constraint {constraint_name}: {exc}"
                    )

    async def add_node(self, node_id: str, label: str, properties: dict) -> None:
        async def _add_node(tx, node_id, label, props):
            query = f"MERGE (n:{label} {{id: $node_id}}) SET n += $props"
            await tx.run(query, node_id=node_id, props=props)

        async with self._driver.session(database=self._database) as session:
            await session.execute_write(_add_node, node_id, label, properties)

    async def add_nodes_batch(self, nodes: list[tuple[str, str, dict]]) -> None:
        """Batch create or update nodes grouped by label using UNWIND.

        Args:
            nodes: List of (node_id, label, properties) tuples
        """
        if not nodes:
            return

        by_label: dict[str, list[dict]] = defaultdict(list)
        for node_id, label, properties in nodes:
            props = dict(properties)
            props["id"] = node_id
            for key, value in props.items():
                if isinstance(value, dict):
                    props[key] = json.dumps(value)
                elif isinstance(value, list):
                    if any(isinstance(x, (dict, list)) for x in value):
                        props[key] = json.dumps(value)
            by_label[label].append(props)

        async with self._driver.session(database=self._database) as session:
            for label, batch in by_label.items():

                async def _add_batch(tx, lbl=label, batch_data=batch):
                    query = f"UNWIND $batch AS row MERGE (n:{lbl} {{id: row.id}}) SET n += row"
                    await tx.run(query, batch=batch_data)

                await session.execute_write(_add_batch)

    async def delete_node(self, node_id: str) -> None:
        """Delete a single node and all its relationships.

        Args:
            node_id: The node ID to delete
        """
        query = "MATCH (n {id: $node_id}) DETACH DELETE n"
        await self.execute_write_query(query, {"node_id": node_id})

    async def delete_nodes_batch(self, node_ids: list[str]) -> None:
        """Batch delete nodes and their relationships using UNWIND.

        Args:
            node_ids: List of node IDs to delete
        """
        if not node_ids:
            return
        query = "UNWIND $ids AS nid MATCH (n {id: nid}) DETACH DELETE n"
        await self.execute_write_query(query, {"ids": node_ids})

    async def add_relationship(
        self, from_id: str, to_id: str, rel_type: str, properties: dict = None
    ) -> None:
        async def _add_rel(tx, f_id, t_id, r_type, props):
            query = (
                f"MATCH (a {{id: $f_id}}), (b {{id: $t_id}}) "
                f"MERGE (a)-[r:{r_type}]->(b) "
                f"SET r += $props"
            )
            await tx.run(query, f_id=f_id, t_id=t_id, props=props or {})

        async with self._driver.session(database=self._database) as session:
            await session.execute_write(_add_rel, from_id, to_id, rel_type, properties)

    async def query(self, cypher: str, parameters: dict = None) -> list[dict]:
        async def _query(tx, cypher, params):
            result = await tx.run(cypher, params or {})
            return [record.data() async for record in result]

        async with self._driver.session(database=self._database) as session:
            return await session.execute_read(_query, cypher, parameters)

    async def execute_write_query(
        self, cypher: str, parameters: dict = None
    ) -> list[dict]:
        async def _query(tx, cypher, params):
            result = await tx.run(cypher, params or {})
            return [record.data() async for record in result]

        async with self._driver.session(database=self._database) as session:
            return await session.execute_write(_query, cypher, parameters)

    async def delete_files(self, project_id: str, file_paths: list[str]) -> None:
        query = """
        MATCH (f:File {project_id: $project_id})
        WHERE f.file_path IN $file_paths
        OPTIONAL MATCH (f)-[:CONTAINS*]->(child)
        DETACH DELETE f, child
        """
        await self.execute_write_query(
            query, {"project_id": project_id, "file_paths": file_paths}
        )

    async def delete_project(self, project_id: str) -> None:
        query = "MATCH (n {project_id: $project_id}) DETACH DELETE n"
        await self.execute_write_query(query, {"project_id": project_id})
