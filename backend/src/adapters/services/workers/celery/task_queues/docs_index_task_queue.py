import asyncio
import logging
import re
import uuid

from src.adapters.enles_wiki.embedding.openai_provider import OpenAIProvider
from src.adapters.repositories.mongo_wiki_doc_repository import (
    MongoWikiDocRepository,
)
from src.adapters.storage.qdrant import QdrantStorage
from src.adapters.storage.mongo import get_mongo_db
from src.dependencies import get_config

from ..celery_worker import worker

logger = logging.getLogger(__name__)


def _chunk_markdown_by_headings(markdown: str) -> list[dict]:
    chunks = []
    current_heading = ""
    current_content_lines: list[str] = []

    for line in markdown.split("\n"):
        if re.match(r"^#{1,4}\s+", line):
            if current_content_lines:
                chunks.append(
                    {
                        "heading": current_heading,
                        "text": "\n".join(current_content_lines).strip(),
                    }
                )
            current_heading = line.lstrip("#").strip()
            current_content_lines = [line]
        else:
            current_content_lines.append(line)

    if current_content_lines:
        chunks.append(
            {
                "heading": current_heading,
                "text": "\n".join(current_content_lines).strip(),
            }
        )

    return [c for c in chunks if c["text"]]


@worker.task(
    name="wiki.index_wiki_docs",
    bind=True,
    queue="wiki_queue",
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 2, "countdown": 10},
)
def index_wiki_docs_task(self, generate_result, repo_id: str):
    async def _run():
        logger.info("Indexing wiki docs for repo %s into Qdrant", repo_id)

        cfg = get_config()

        db = get_mongo_db()
        wiki_repo = MongoWikiDocRepository(db)
        wiki_doc = await wiki_repo.get_by_repo_id(repo_id)

        if not wiki_doc or not wiki_doc.sections:
            logger.warning("No wiki docs to index for repo %s", repo_id)
            return

        collection_name = f"repo_{repo_id}_docs"

        embedding_provider = OpenAIProvider(cfg.embedding)
        qdrant = QdrantStorage(cfg.qdrant)

        await qdrant.delete_collection(collection_name)

        dim_result = await embedding_provider.get_dimension()
        if dim_result.is_err():
            logger.error("Failed to get dimension: %s", dim_result.err_value)
            return
        dimension = dim_result.ok_value

        await qdrant.ensure_collection(
            collection_name=collection_name,
            dimension=dimension,
        )
        logger.info("Ensured collection %s", collection_name)

        all_chunks = []
        sorted_sections = sorted(wiki_doc.sections.items(), key=lambda x: x[0])
        for slug, section in sorted_sections:
            section_chunks = _chunk_markdown_by_headings(section.content_markdown)
            for chunk in section_chunks:
                chunk["section_slug"] = slug
                chunk["repo_id"] = repo_id
                chunk["source"] = "wiki_doc"
                chunk["verified"] = section.verified
                all_chunks.append(chunk)

        if not all_chunks:
            logger.warning("No chunks to index for repo %s", repo_id)
            return

        batch_size = cfg.embedding.batch_size
        total_indexed = 0

        for i in range(0, len(all_chunks), batch_size):
            batch = all_chunks[i : i + batch_size]
            texts = [c["text"] for c in batch]
            embed_result = await embedding_provider.embed_documents(texts)
            if embed_result.is_err():
                logger.error("Embedding failed: %s", embed_result.err_value)
                return

            vectors = embed_result.ok_value

            for chunk, vector in zip(batch, vectors):
                point_id = str(uuid.uuid4())
                payload = {
                    "text": chunk["text"][:4000],
                    "heading": chunk["heading"],
                    "section_slug": chunk["section_slug"],
                    "repo_id": chunk["repo_id"],
                    "source": chunk["source"],
                    "verified": chunk["verified"],
                    "original_id": point_id,
                }
                await qdrant.upsert(
                    collection_name=collection_name,
                    node_id=point_id,
                    vector=vector,
                    metadata=payload,
                )
                total_indexed += 1

        logger.info(
            "Indexed %d wiki doc chunks for repo %s",
            total_indexed,
            repo_id,
        )

    return asyncio.run(_run())
