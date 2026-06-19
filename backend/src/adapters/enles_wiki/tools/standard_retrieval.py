import logging
from typing import Dict, Any, List

from src.app.enles_wiki.tools.retrieval import CodeRetrievalTool
from src.app.enles_wiki.retriever import Retriever
from src.adapters.enles_wiki.services.reranker import SimpleReRanker
from src.adapters.services.context_window_manager import DefaultContextWindowManager
from src.app.services.context_window_manager import ContextItem

logger = logging.getLogger(__name__)


class StandardCodeRetrievalTool(CodeRetrievalTool):
    def __init__(
        self,
        retriever: Retriever,
        reranker: SimpleReRanker = None,
        context_manager: DefaultContextWindowManager = None,
    ):
        self._retriever = retriever
        self._reranker = reranker or SimpleReRanker()
        self._context_manager = context_manager or DefaultContextWindowManager()

    async def retrieve_context(
        self, 
        project_id: str, 
        query: str, 
        top_k: int = 15,
        rerank_top_k: int = 8
    ) -> List[Dict[str, Any]]:
        logger.info(f"Retrieving context for: {query[:50]}...")
        
        result = await self._retriever.retrieve(
            query=query, top_k=top_k, project_id=project_id
        )
        
        if result.is_err():
            logger.error(f"Retrieval failed: {result.err_value}")
            return []

        items = result.ok_value
        
        # Rerank
        reranked_items = await self._reranker.rerank(
            query=query,
            candidates=items,
            top_k=rerank_top_k,
        )
        
        # Format for context manager
        context_items = [
            ContextItem(
                node_id=item.node_id,
                file_path=item.file_path,
                start_line=item.start_line,
                end_line=item.end_line,
                code_text=item.code_text,
                score=item.score,
            )
            for item in reranked_items
        ]
        
        # Fit in context window
        fitted_items, _ = self._context_manager.fit_context(context_items)
        
        return [
            {
                "node_id": item.node_id,
                "file_path": item.file_path,
                "start_line": item.start_line,
                "end_line": item.end_line,
                "code_text": item.code_text,
                "score": item.score,
            }
            for item in fitted_items
        ]
