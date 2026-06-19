from datetime import datetime

from sqlalchemy import select, delete, func, or_, literal
from sqlalchemy.ext.asyncio.session import AsyncSession

from src.domain.sql_models import Repo, GithubRepo, UserGithub, User
from src.app.repositories.repo_repository import (
    RepoRepository as RepoRepositoryInterface,
)


class RepoRepository(RepoRepositoryInterface):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, repo: Repo):
        self.session.add(repo)

    async def list_by_user(self, user_id: str) -> list[Repo]:
        result = await self.session.execute(select(Repo).where(Repo.user_id == user_id))
        return list(result.scalars().all())

    async def get_by_id(self, repo_id: str, user_id: str | None = None) -> Repo | None:
        query = select(Repo).where(Repo.id == repo_id)
        if user_id:
            query = query.where(Repo.user_id == user_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def update_status(
        self, repo_id: str, status: str, error_log: str | None = None
    ) -> Repo | None:
        repo = await self.get_by_id(repo_id)
        if not repo:
            return None
        repo.status = status
        repo.error_log = error_log
        repo.updated_at = datetime.now()
        self.session.add(repo)
        return repo

    async def update_local_path(self, repo_id: str, local_path: str) -> Repo | None:
        repo = await self.get_by_id(repo_id)
        if not repo:
            return None
        repo.local_path = local_path
        repo.updated_at = datetime.now()
        self.session.add(repo)
        return repo

    async def update_commit_hash(self, repo_id: str, commit_hash: str) -> Repo | None:
        repo = await self.get_by_id(repo_id)
        if not repo:
            return None
        repo.last_commit_hash = commit_hash
        repo.updated_at = datetime.now()
        self.session.add(repo)
        return repo

    async def delete_by_id(
        self, repo_id: str, user_id: str | None = None
    ) -> Repo | None:
        repo = await self.get_by_id(repo_id, user_id)
        if not repo:
            return None
        
        await self.session.delete(repo)
        return repo

    async def delete_all_by_user(self, user_id: str):
        await self.session.execute(delete(Repo).where(Repo.user_id == user_id))

    async def update_fingerprint(self, repo_id: str, fingerprint: dict) -> Repo | None:
        repo = await self.get_by_id(repo_id)
        if not repo:
            return None
        repo.fingerprint = fingerprint
        repo.updated_at = datetime.now()
        self.session.add(repo)
        return repo

    async def update_progress(
        self,
        repo_id: str,
        processed_files: int,
        total_files: int,
        percentage: float | None = None,
    ) -> Repo | None:
        repo = await self.get_by_id(repo_id)
        if not repo:
            return None
        repo.processed_files = processed_files
        repo.total_files = total_files
        if percentage is not None:
            repo.progress = round(percentage, 2)
        elif total_files > 0:
            repo.progress = round((processed_files / total_files) * 100, 2)
        repo.updated_at = datetime.now()
        self.session.add(repo)
        return repo

    async def set_progress(self, repo_id: str, percentage: float) -> Repo | None:
        """Set the overall progress percentage without touching file counts.

        Used for phase milestones (cloning/scanning/finalizing) that aren't tied
        to a real processed/total file count.
        """
        repo = await self.get_by_id(repo_id)
        if not repo:
            return None
        repo.progress = round(percentage, 2)
        repo.updated_at = datetime.now()
        self.session.add(repo)
        return repo

    async def validate_user_access(self, repo_id: str, user_id: str) -> bool:
        repo = await self.get_by_id(repo_id, user_id)
        return repo is not None

    async def get_active_repos(self) -> list[Repo]:
        """Fetch repos that are currently in an active (in-progress) state.

        Includes wiki_generating so zombie-cleanup can recover repos stuck
        in wiki generation after a crash.
        """
        from src.domain.models import RepoStatus

        active_statuses = [
            RepoStatus.pending.value,
            RepoStatus.cloning.value,
            RepoStatus.scanning.value,
            RepoStatus.processing.value,
            RepoStatus.indexing.value,
            RepoStatus.wiki_generating.value,
        ]
        query = select(Repo).where(Repo.status.in_(active_statuses))
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def list_active_indexing(self) -> list:
        """Repos in an active ingestion state (status pending→wiki_generating), for the live-jobs tile."""
        result = await self.session.execute(
            select(Repo).where(
                Repo.status.in_(["pending", "cloning", "scanning", "processing", "indexing", "wiki_generating"])
            )
        )
        return list(result.scalars().all())

    async def list_for_admin(
        self,
        search: str | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict], int]:
        """List all repos with owner and GitHub metadata for admin view."""
        ssh_url_expr = func.concat(literal("git@github.com:"), GithubRepo.full_name, literal(".git"))
        join_cond = or_(Repo.git_url == GithubRepo.clone_url, Repo.git_url == ssh_url_expr)

        base = (
            select(
                Repo,
                func.coalesce(GithubRepo.private, False).label("is_private"),
                GithubRepo.description.label("gh_description"),
                GithubRepo.language.label("gh_language"),
                GithubRepo.stargazers_count.label("gh_stars"),
                GithubRepo.full_name.label("gh_full_name"),
                UserGithub.github_username.label("owner_github_username"),
                User.username.label("owner_username"),
                User.email.label("owner_email"),
                User.avatar_url.label("owner_avatar_url"),
            )
            .outerjoin(GithubRepo, join_cond)
            .outerjoin(UserGithub, Repo.user_id == UserGithub.id)
            .outerjoin(User, UserGithub.user_id == User.id)
        )

        count_base = (
            select(func.count(Repo.id))
            .outerjoin(GithubRepo, join_cond)
        )

        if search:
            search_filter = or_(
                Repo.name.ilike(f"%{search}%"),
                Repo.local_path.ilike(f"%{search}%"),
            )
            base = base.where(search_filter)
            count_base = count_base.where(search_filter)

        if status:
            base = base.where(Repo.status == status)
            count_base = count_base.where(Repo.status == status)

        total = (await self.session.execute(count_base)).scalar() or 0

        rows = (
            await self.session.execute(
                base.order_by(Repo.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        ).all()

        result = []
        for row in rows:
            repo_dict = {c.name: getattr(row.Repo, c.name) for c in Repo.__table__.columns}
            repo_dict["is_private"] = row.is_private
            repo_dict["gh_description"] = row.gh_description
            repo_dict["gh_language"] = row.gh_language
            repo_dict["gh_stars"] = row.gh_stars
            repo_dict["gh_full_name"] = row.gh_full_name
            repo_dict["owner_github_username"] = row.owner_github_username
            repo_dict["owner_username"] = row.owner_username
            repo_dict["owner_email"] = row.owner_email
            repo_dict["owner_avatar_url"] = row.owner_avatar_url
            result.append(repo_dict)

        return result, total

    async def find_by_git_url(self, git_url: str) -> list[Repo]:
        """Fetch all repos with matching git_url."""
        query = select(Repo).where(Repo.git_url == git_url)
        result = await self.session.execute(query)
        return list(result.scalars().all())
