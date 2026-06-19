from abc import ABC, abstractmethod

from src.domain.models import RepoStatus


class IngestionProgressService(ABC):
    @abstractmethod
    async def initialize_progress(self, repo_id: str, total_files: int) -> None:
        pass

    @abstractmethod
    async def update_progress(
        self, repo_id: str, processed_files: int, total_files: int
    ) -> None:
        pass

    @abstractmethod
    async def update_phase(
        self, repo_id: str, phase: str, percentage: float | None = None
    ) -> None:
        pass

    @abstractmethod
    async def update_wiki_progress(
        self, repo_id: str, done_sections: int, total_sections: int
    ) -> None:
        pass

    @abstractmethod
    async def update_fingerprint(self, repo_id: str, fingerprint: dict) -> None:
        pass

    @abstractmethod
    async def update_status(self, repo_id: str, status: RepoStatus) -> None:
        pass

    @abstractmethod
    async def finalize(
        self,
        repo_id: str,
        status: RepoStatus,
        local_path: str,
        commit_hash: str | None = None,
    ) -> None:
        pass

    @abstractmethod
    async def transition_to_wiki_phase(
        self,
        repo_id: str,
        local_path: str,
        commit_hash: str | None = None,
    ) -> None:
        """Transition repo from indexing-complete state to wiki generation phase.

        Updates DB status to wiki_generating, persists local_path/commit_hash,
        marks the ingestion job as completed, and publishes a wiki_start SSE event
        so the frontend stays connected during wiki generation.

        Args:
            repo_id: Repository identifier
            local_path: Local cloned path to persist
            commit_hash: Final commit hash to persist
        """
        pass

    @abstractmethod
    async def finalize_wiki_phase(self, repo_id: str) -> None:
        """Mark wiki generation as complete, set repo status to indexed, emit complete event.

        Args:
            repo_id: Repository identifier
        """
        pass

    @abstractmethod
    async def mark_failed(self, repo_id: str, error_message: str) -> None:
        pass

    @abstractmethod
    async def emit_warning(self, repo_id: str, message: str) -> None:
        """Emit a non-fatal warning/error message to the client in realtime."""
        pass

    @abstractmethod
    async def cleanup_zombies(self) -> int:
        pass
