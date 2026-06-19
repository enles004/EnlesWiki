from libs.result import Error, Return, Result
from config import RetrievalConfig
from src.app.enles_wiki.graph import Graph
from src.app.enles_wiki.provider import Provider
from src.app.enles_wiki.retriever import Retriever
from src.app.enles_wiki.vector import Vector
from src.domain.models import SearchResult
from src.adapters.enles_wiki.retrieval.query_processor import (
    QueryProcessor,
    ProcessedQuery,
)
from src.adapters.enles_wiki.retrieval.bm25_indexer import BM25Indexer
from src.adapters.enles_wiki.retrieval.rrf_fusion import RRFFusion
from src.adapters.enles_wiki.retrieval.mmr_reranker import MMRReranker
from src.adapters.enles_wiki.retrieval.retrieval_evaluator import RetrievalEvaluator
from src.adapters.enles_wiki.nlp.vietnamese import VietnameseNLP


import logging
import asyncio
import pickle
import os
from pathlib import Path

logger = logging.getLogger(__name__)


class HybridRetriever(Retriever):
    REL_WEIGHTS = {
        "CALLS": 0.8,
        "EXTENDS": 0.8,
        "IMPLEMENTS": 0.8,
        "DEFINED_IN": 0.6,
        "IMPORTS": 0.4,
        "CONTAINS": 0.3,
    }

    def __init__(
        self,
        embedding_provider: Provider,
        vector_storage: Vector,
        graph_storage: Graph,
        config: RetrievalConfig,
    ):
        self.embedding_provider = embedding_provider
        self.vector_storage = vector_storage
        self.graph_storage = graph_storage
        self.setting = config
        min_length = getattr(config, "min_query_length", 2)
        self._query_processor = QueryProcessor(min_length=min_length)

        enable_bm25 = getattr(config, "enable_bm25", True)
        semantic_weight = getattr(config, "semantic_weight", 0.7)
        bm25_weight = getattr(config, "structural_weight", 0.3)

        self._bm25_indexer = BM25Indexer() if enable_bm25 else None
        self._semantic_weight = semantic_weight
        self._bm25_weight = bm25_weight
        self._bm25_indexed_projects = set()

        rrf_k = getattr(config, "rrf_k", 60)
        self._rrf = RRFFusion(k=rrf_k)
        self._use_rrf = getattr(config, "use_rrf", True)

        mmr_lambda = getattr(config, "mmr_lambda", 0.7)
        self._mmr = MMRReranker(lambda_param=mmr_lambda)
        self._use_mmr = getattr(config, "use_mmr", True)

        self._evaluator = RetrievalEvaluator()
        self._vn_nlp = VietnameseNLP()
        self._enable_evaluation = getattr(config, "enable_evaluation", False)

    async def retrieve(
        self, query: str, top_k: int = 5, project_id: str | None = None
    ) -> Result[list[SearchResult], Error]:
        # 0. Process query with NLP
        processed = self._query_processor.process(query)
        if not processed.tokens:
            logger.warning(f"Query too short or empty: {query}")
            return Return.ok([])

        logger.info(
            f"Query processed: lang={processed.language}, intent={processed.intent}, tokens={processed.tokens}"
        )

        # 1. Embed current query (still use original for semantic)
        embed_query = (
            self._vn_nlp.normalize(query)
            if self._vn_nlp.is_vietnamese(query)
            else query
        )
        embed_result = await self.embedding_provider.embed_query(embed_query)
        if embed_result.is_err():
            return embed_result

        query_vector = embed_result.ok_value
        collection_name = f"repo_{project_id}" if project_id else "global"

        # 2. Vector Search (Finding seed nodes) & BM25 Search executed concurrently
        vector_task = self.vector_storage.search(
            collection_name=collection_name, query_vector=query_vector, limit=top_k
        )
        bm25_task = self._bm25_search(query, processed, project_id) if (self._bm25_indexer and project_id) else asyncio.sleep(0, result=[])

        vector_results, bm25_results = await asyncio.gather(vector_task, bm25_task)

        search_results_dict = {}
        seed_node_ids = []

        # Collect original IDs for fetching properties from Neo4j
        original_ids = []
        qdrant_meta_map = {}  # Store score and other metadata from Qdrant

        for hit in vector_results:
            metadata = hit.get("metadata", {})
            original_id = metadata.get("original_id")
            if original_id:
                original_ids.append(original_id)
                qdrant_meta_map[original_id] = {
                    "score": hit.get("score", 0.0),
                    "file_path": metadata.get("file_path", ""),
                    "start_line": metadata.get("start_line", 0),
                    "end_line": metadata.get("end_line", 0),
                }

        # 2.5 & 3. Optimized Single-Query Retrieval (Fetch Props + Expansion)
        if self.graph_storage and original_ids:
            try:
                # Unified query: Fetch seed properties AND related neighbors in one go
                # Using pattern comprehension to limit neighbors per node (max 5) to avoid explosion
                fetch_query = """
                MATCH (n)
                WHERE n.id IN $ids
                RETURN 
                    n.id as id, 
                    properties(n) as props,
                    [(n)-[r]-(m) | {id: m.id, props: properties(m), rel: type(r)}][..5] as neighbors
                """

                results = await self.graph_storage.query(
                    fetch_query, {"ids": original_ids}
                )

                for hit in results:
                    # Process Seed Node
                    node_id = hit.get("id")
                    props = hit.get("props", {})
                    neighbors = hit.get("neighbors", [])

                    q_meta = qdrant_meta_map.get(node_id, {})

                    if node_id not in search_results_dict:
                        res = SearchResult(
                            code_text=props.get("content", ""),
                            file_path=props.get(
                                "file_path", q_meta.get("file_path", "")
                            ),
                            start_line=props.get(
                                "start_line", q_meta.get("start_line", 0)
                            ),
                            end_line=props.get("end_line", q_meta.get("end_line", 0)),
                            node_id=node_id,
                            score=q_meta.get("score", 0.0),
                            metadata=props,
                        )
                        search_results_dict[node_id] = res
                        seed_node_ids.append(node_id)

                    query_tokens = set(query.lower().split())

                    for neighbor in neighbors:
                        neigh_id = neighbor.get("id")
                        if neigh_id in search_results_dict:
                            continue

                        neigh_props = neighbor.get("props", {})
                        rel_type = neighbor.get("rel")

                        weight = self.REL_WEIGHTS.get(rel_type, 0.5)

                        seed_score = search_results_dict[node_id].score
                        neighbor_score = seed_score * weight

                        neigh_content = neigh_props.get("content", "")
                        if not self._filter_neighbor(
                            neigh_content, query_tokens, neighbor_score
                        ):
                            continue

                        neigh_res = SearchResult(
                            code_text=neigh_props.get("content", ""),
                            file_path=neigh_props.get("file_path", ""),
                            start_line=neigh_props.get("start_line", 0),
                            end_line=neigh_props.get("end_line", 0),
                            node_id=neigh_id,
                            score=round(neighbor_score, 4),
                            metadata={
                                **neigh_props,
                                "is_neighbor": True,
                                "rel_type": rel_type,
                                "weight": weight,
                                "source_node": node_id,
                            },
                        )
                        search_results_dict[neigh_id] = neigh_res

                logger.info(
                    f"Hybrid Retrieval: Processed {len(seed_node_ids)} seeds and found {len(search_results_dict) - len(seed_node_ids)} neighbors in single query."
                )

            except Exception as e:
                logger.error(f"Unified graph retrieval failed: {e}")
                # Fallback to just Qdrant metadata if Graph fails
                for oid, q_meta in qdrant_meta_map.items():
                    if oid not in search_results_dict:
                        res = SearchResult(
                            code_text="",
                            file_path=q_meta.get("file_path", ""),
                            start_line=q_meta.get("start_line", 0),
                            end_line=q_meta.get("end_line", 0),
                            node_id=oid,
                            score=q_meta.get("score", 0.0),
                            metadata={},
                        )
                        search_results_dict[oid] = res
        else:
            # Fallback if graph storage is not available or no original_ids found
            for oid, q_meta in qdrant_meta_map.items():
                res = SearchResult(
                    code_text="",
                    file_path=q_meta.get("file_path", ""),
                    start_line=q_meta.get("start_line", 0),
                    end_line=q_meta.get("end_line", 0),
                    node_id=oid,
                    score=q_meta.get("score", 0.0),
                    metadata={},
                )
                search_results_dict[oid] = res

        # Convert back to list and sort by score
        final_results = sorted(
            search_results_dict.values(), key=lambda x: x.score, reverse=True
        )

        # 4. BM25 Enhancement with RRF or weighted merge (using pre-fetched concurrent bm25_results)
        if self._bm25_indexer and project_id:
            if self._use_rrf:
                final_results = self._rrf.fuse(final_results, bm25_results)
                logger.info("Applied RRF fusion for semantic + BM25 merge")
            else:
                final_results = self._merge_with_bm25(final_results, bm25_results)
                logger.info("Applied weighted merge for semantic + BM25")

        # 5. MMR Diversification
        if self._use_mmr and len(final_results) > top_k:
            result_vectors = await self._fetch_result_vectors(
                final_results, collection_name
            )
            mmr_result = self._mmr.rerank(
                final_results,
                query_vector=query_vector,
                result_vectors=result_vectors or None,
                top_k=top_k * 2,
            )
            if mmr_result.is_ok():
                final_results = mmr_result.ok_value
                logger.info(f"MMR reranked to {len(final_results)} diverse results")
            else:
                logger.warning(f"MMR skipped: {mmr_result.err_value.message}")

        # 6. Optional evaluation logging
        if self._enable_evaluation:
            eval_result = self._evaluator.evaluate_retrieval(final_results, query)
            logger.info(f"Retrieval evaluation: {eval_result.to_dict()}")

        return Return.ok(final_results[: top_k * 2])

    def _filter_neighbor(
        self,
        neighbor_content: str,
        query_tokens: set[str],
        neighbor_score: float,
        min_relevance: float = 0.05,
    ) -> bool:
        if neighbor_score < 0.1:
            return False
        if not neighbor_content or not query_tokens:
            return True
        content_lower = neighbor_content.lower()
        overlap = sum(1 for t in query_tokens if t in content_lower)
        relevance = overlap / max(len(query_tokens), 1)
        return relevance >= min_relevance

    def _get_bm25_cache_path(self, project_id: str) -> Path:
        backend_dir = Path(__file__).parent.parent.parent.parent.parent
        cache_dir = backend_dir / "static" / "bm25_cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        return cache_dir / f"{project_id}.pkl"

    async def _bm25_search(
        self, query: str, processed: ProcessedQuery, project_id: str
    ) -> list[tuple[str, float]]:
        """Perform BM25 search"""
        if not self._bm25_indexer:
            return []

        if project_id not in self._bm25_indexed_projects:
            cache_file = self._get_bm25_cache_path(project_id)
            if cache_file.exists():
                try:
                    with open(cache_file, "rb") as f:
                        cached_state = pickle.load(f)

                    self._bm25_indexer._bm25 = cached_state.get("bm25")
                    self._bm25_indexer._doc_ids = cached_state.get("doc_ids", [])
                    self._bm25_indexer._num_docs = cached_state.get("num_docs", 0)
                    self._bm25_indexer._indexed = cached_state.get("indexed", False)
                    self._bm25_indexer._doc_token_freqs = cached_state.get("doc_token_freqs", [])

                    self._bm25_indexed_projects.add(project_id)
                    logger.info(f"Successfully loaded BM25 index from disk cache for project {project_id}")
                except Exception as e:
                    logger.warning(f"Failed to load pickled BM25 index cache for {project_id}: {e}, rebuilding...")
                    await self._build_bm25_index(project_id)
            else:
                await self._build_bm25_index(project_id)

        boost_names = processed.code_entities if processed.code_entities else None

        return self._bm25_indexer.search(query, top_k=20, boost_names=boost_names)

    async def _build_bm25_index(self, project_id: str):
        """Build BM25 index from vector storage and serialize to local disk cache"""
        try:
            collection_name = f"repo_{project_id}"
            all_points = await self.vector_storage.get_all(collection_name)

            if not all_points:
                self._bm25_indexed_projects.add(project_id)
                logger.warning(
                    f"No points found in collection for project {project_id}, BM25 index empty"
                )
                return

            documents = []
            for point in all_points:
                metadata = point.get("metadata", {})
                content = metadata.get("content", "")
                if not content:
                    description = metadata.get("description", "")
                    sem = metadata.get("semantic_metadata", {})
                    summary = sem.get("summary", "") if isinstance(sem, dict) else ""
                    file_summary = metadata.get("file_summary", "")
                    content = f"{description} {summary} {file_summary}".strip()
                documents.append(
                    {
                        "id": metadata.get("original_id", ""),
                        "name": metadata.get("name", ""),
                        "content": content,
                        "file_path": metadata.get("file_path", ""),
                    }
                )

            self._bm25_indexer.index(documents)
            self._bm25_indexed_projects.add(project_id)
            logger.info(
                f"BM25 index built for project {project_id} with {len(documents)} documents"
            )

            # Persist index state to pickled file
            try:
                cache_file = self._get_bm25_cache_path(project_id)
                state = {
                    "bm25": self._bm25_indexer._bm25,
                    "doc_ids": self._bm25_indexer._doc_ids,
                    "num_docs": self._bm25_indexer._num_docs,
                    "indexed": self._bm25_indexer._indexed,
                    "doc_token_freqs": self._bm25_indexer._doc_token_freqs,
                }
                with open(cache_file, "wb") as f:
                    pickle.dump(state, f)
                logger.info(f"Saved BM25 index cache to {cache_file}")
            except Exception as cache_err:
                logger.warning(f"Failed to persist BM25 index cache to disk: {cache_err}")

        except Exception as e:
            logger.error(f"Failed to build BM25 index: {e}")

    def _merge_with_bm25(
        self,
        semantic_results: list[SearchResult],
        bm25_results: list[tuple[str, float]],
    ) -> list[SearchResult]:
        """Merge semantic and BM25 results with weights"""
        if not bm25_results:
            return semantic_results

        bm25_dict = {doc_id: score for doc_id, score in bm25_results}

        max_bm25 = max(bm25_dict.values()) if bm25_dict else 1.0

        merged = []
        for res in semantic_results:
            orig_score = res.score

            bm25_score = bm25_dict.get(res.node_id, 0)
            if bm25_score > 0:
                norm_bm25 = bm25_score / max_bm25

                final_score = (
                    orig_score * self._semantic_weight + norm_bm25 * self._bm25_weight
                )
            else:
                final_score = orig_score * self._semantic_weight

            new_res = SearchResult(
                code_text=res.code_text,
                file_path=res.file_path,
                start_line=res.start_line,
                end_line=res.end_line,
                node_id=res.node_id,
                score=round(final_score, 4),
                metadata=res.metadata,
            )
            merged.append(new_res)

        return sorted(merged, key=lambda x: x.score, reverse=True)

    async def _fetch_result_vectors(
        self, results: list[SearchResult], collection_name: str
    ) -> dict[str, list[float]]:
        """Fetch embedding vectors from vector storage for MMR diversification.

        Args:
            results: Search results to fetch vectors for
            collection_name: Qdrant collection name

        Returns:
            Dict mapping node_id to embedding vector
        """
        try:
            node_ids = [r.node_id for r in results if r.node_id]
            if not node_ids:
                return {}
            return await self.vector_storage.get_vectors(collection_name, node_ids)
        except Exception as e:
            logger.warning(f"Failed to fetch result vectors for MMR: {e}")
            return {}
