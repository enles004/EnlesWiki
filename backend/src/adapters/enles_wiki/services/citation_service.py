import logging

logger = logging.getLogger(__name__)


class CitationService:
    """
    Builds and enriches citation lists from orchestrator output.

    Merges code snippets from semantic context and graph context nodes,
    then populates missing code content by querying Neo4j.
    """

    def __init__(self, neo4j_storage):
        self._neo4j = neo4j_storage

    def build(self, context: list[dict], graph_context: dict) -> list[dict]:
        """
        Merge retrieval snippets and graph nodes into a deduplicated citation list.

        Filters out wiki documents and doc_ nodes. Graph nodes not already present
        in context are appended with empty code_text for later enrichment.

        Args:
            context: Code snippets from the retriever.
            graph_context: Graph nodes and edges from the Gnar agent.

        Returns:
            Deduplicated list of citation dicts.
        """
        citations = [
            dict(c)
            for c in context
            if not c.get("file_path", "").startswith("wiki:")
            and not c.get("node_id", "").startswith("doc_")
        ]
        existing_ids = {c.get("node_id") for c in citations if c.get("node_id")}

        if graph_context:
            for n in graph_context.get("nodes", [])[:20]:
                if not isinstance(n, dict):
                    continue
                nid = n.get("node_id", "") or n.get("id", "")
                fp = n.get("file_path", "")
                if nid.startswith("doc_") or fp.startswith("wiki:"):
                    continue
                if nid in existing_ids:
                    continue
                citations.append(
                    {
                        "node_id": nid,
                        "file_path": fp,
                        "start_line": n.get("start_line", 0),
                        "end_line": n.get("end_line", 0),
                        "score": n.get("score", 0.0),
                        "code_text": "",
                        "name": n.get("name", ""),
                        "type": n.get("type", ""),
                    }
                )
                existing_ids.add(nid)

        return citations

    async def enrich(self, citations: list[dict], project_id: str) -> list[dict]:
        """
        Populate missing code_text fields by fetching content from Neo4j.

        Args:
            citations: Citation list potentially containing empty code_text entries.
            project_id: Project identifier used to scope the Neo4j query.

        Returns:
            Citations with code_text populated where available.
        """
        empty_ids = [
            c["node_id"]
            for c in citations
            if c.get("node_id") and not c.get("code_text")
        ]
        if not empty_ids:
            return citations

        try:
            ids_str = ", ".join([f'"{nid}"' for nid in empty_ids])
            query = f"""
            MATCH (n {{project_id: $project_id}})
            WHERE n.id IN [{ids_str}]
            RETURN n.id AS id, n.content AS content
            """
            rows = await self._neo4j.query(query, {"project_id": project_id})
            content_map = {
                r["id"]: r.get("content", "") for r in rows if r.get("content")
            }
            for c in citations:
                if not c.get("code_text") and c.get("node_id") in content_map:
                    c["code_text"] = content_map[c["node_id"]]
        except Exception as e:
            logger.warning("Failed to enrich citation content: %s", e)

        return citations
