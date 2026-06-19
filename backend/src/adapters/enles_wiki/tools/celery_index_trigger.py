import logging
from typing import Dict, Any, Callable
from src.app.enles_wiki.tools.index_trigger import IndexTriggerTool
from src.app.use_cases.repos.index_repo import IndexRepoUseCase, IndexRepoCommand

logger = logging.getLogger(__name__)

class CeleryIndexTriggerTool(IndexTriggerTool):
    def __init__(self, use_case_factory: Callable[[], IndexRepoUseCase]):
        self._use_case_factory = use_case_factory

    async def trigger_indexing(
        self, user_id: str, project_id: str
    ) -> Dict[str, Any]:
        """
        Triggers project indexing by calling the Use Case via factory.
        Authority and status checks are handled within the Use Case.
        """
        try:
            use_case = self._use_case_factory()
            command = IndexRepoCommand(
                user_id=user_id,
                repo_id=project_id,
                force=False
            )
            result = await use_case.execute(command)
            
            if result.is_err():
                return {"message": result.err_value.message}
                
            repo = result.ok_value.repo
            return {"message": f"Đã bắt đầu lập chỉ mục lại cho `{repo.name}` thành công."}

        except Exception as e:
            logger.error(f"Tool failed to trigger indexing: {e}")
            return {"message": "Lỗi khi yêu cầu lập chỉ mục.", "error": str(e)}

    async def get_indexing_status(
        self, project_id: str
    ) -> Dict[str, Any]:
        return {"status": "unknown"}
