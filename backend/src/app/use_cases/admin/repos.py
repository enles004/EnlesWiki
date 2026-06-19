import logging
import re
from dataclasses import dataclass

from libs.result import Error, Result, Return
from src.app.services.unit_of_work import UnitOfWork
from src.domain.sql_models import Repo


def _derive_github_url(git_url: str | None) -> str | None:
    """
    Convert a git clone URL (HTTPS or SSH) to a GitHub web URL.

    Examples:
        https://github.com/owner/repo.git  ->  https://github.com/owner/repo
        git@github.com:owner/repo.git      ->  https://github.com/owner/repo
    """
    if not git_url:
        return None
    if git_url.startswith("https://github.com/"):
        return re.sub(r"\.git$", "", git_url)
    if git_url.startswith("git@github.com:"):
        path = re.sub(r"\.git$", "", git_url[len("git@github.com:"):])
        return f"https://github.com/{path}"
    return None

logger = logging.getLogger(__name__)


@dataclass
class ListReposCommand:
    search: str | None = None
    status: str | None = None
    page: int = 1
    page_size: int = 20


@dataclass
class ListReposResult:
    repos: list[dict]
    total: int


class ListAdminReposUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: ListReposCommand) -> Result[ListReposResult, Error]:
        """
        Execute the list repos use case.

        Args:
            command: ListReposCommand with search, status, pagination params

        Returns:
            Result containing paginated repos with GitHub metadata and owner info
        """
        try:
            async with self.unit_of_work as uow:
                repos, total = await uow.repo_repository.list_for_admin(
                    search=command.search,
                    status=command.status,
                    page=command.page,
                    page_size=command.page_size,
                )
                for repo in repos:
                    repo["github_url"] = _derive_github_url(repo.get("git_url"))
                return Return.ok(ListReposResult(repos=repos, total=total))
        except Exception as e:
            logger.error(f"Failed to list repos: {e}", exc_info=True)
            return Return.err(Error(code="list_repos_failed", message=str(e)))


@dataclass
class ReindexRepoCommand:
    repo_id: str
    admin_id: str


class ReindexRepoUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: ReindexRepoCommand) -> Result[Repo, Error]:
        try:
            from src.adapters.services.workers.celery.task_queues.ingestion_task_queue import ingestion_phase1_task

            async with self.unit_of_work as uow:
                repo = await uow.repo_repository.get_by_id(command.repo_id)
                if not repo:
                    return Return.err(Error(code="repo_not_found", message="Repository not found"))

                repo.status = "pending"
                repo.error_log = None
                repo.progress = 0
                await uow.session.commit()

                ingestion_phase1_task.delay(
                    repo_dict={
                        "id": repo.id,
                        "name": repo.name,
                        "local_path": repo.local_path,
                        "default_branch": repo.default_branch,
                    },
                    github_token=None,
                    user_id=command.admin_id,
                )

                return Return.ok(repo)
        except Exception as e:
            logger.error(f"Failed to reindex repo: {e}", exc_info=True)
            return Return.err(Error(code="reindex_failed", message=str(e)))
