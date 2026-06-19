import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import Neo4jConfig
from src.adapters.storage.neo4j import Neo4jStorage


def test_constructs_without_running_event_loop():
    """Sync FastAPI dependencies are resolved in a threadpool (no event
    loop). The constructor used to call asyncio.create_task unconditionally,
    crashing every /graph endpoint with 'no running event loop'."""
    storage = Neo4jStorage(
        config=Neo4jConfig(
            uri="bolt://localhost:7687",
            username="neo4j",
            password="test",
            database="neo4j",
        )
    )
    assert storage._driver is not None
