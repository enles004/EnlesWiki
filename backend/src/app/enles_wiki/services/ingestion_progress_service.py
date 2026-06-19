import json
from datetime import datetime

from src.app.services.redis import Redis
from src.app.services.ingestion_progress_service import IngestionProgressService
from src.domain.models import RepoStatus, JobStatus


# Overall pipeline progress is split into phase bands so the bar advances
# smoothly end-to-end instead of jumping. The two long phases — file indexing
# (scaled by real processed/total files) and wiki generation (scaled by real
# done/total sections) — each get their own band so neither one "freezes".
_INDEX_START = 10.0
_INDEX_END = 50.0
_WIKI_START = 55.0
_WIKI_END = 98.0
_PHASE_PCT = {
    "cloning": 5.0,
    "scanning": 10.0,
    "indexing": 10.0,
    "finalizing": 53.0,
    "wiki_generating": 55.0,
    "complete": 100.0,
}


class StandardIngestionProgressService(IngestionProgressService):
    def __init__(
        self,
        uow_factory: callable,
        redis_service: Redis | None = None,
    ):
        self.uow_factory = uow_factory
        self.redis_service = redis_service

    async def _publish(self, repo_id: str, event_type: str, data: dict):
        message = {"type": event_type, "repo_id": repo_id, **data}

        # Redis pub/sub for SSE
        if self.redis_service:
            try:
                await self.redis_service.publish(
                    f"repo_progress:{repo_id}",
                    json.dumps(message, default=str),
                )
            except Exception as e:
                import logging
                logging.getLogger(__name__).warning(f"Redis publish failed: {e}")

    async def initialize_progress(self, repo_id: str, total_files: int) -> None:
        async with self.uow_factory() as uow:
            await uow.repo_repository.update_progress(
                repo_id, processed_files=0, total_files=total_files
            )

        # Update Job Status
        async with self.uow_factory() as uow:
            job = await uow.ingestion_job_repository.latest_for_repo(repo_id)
            if job:
                await uow.ingestion_job_repository.update_status(
                    job_id=job.id,
                    status=JobStatus.in_progress,
                    started_at=datetime.now(),
                )

        await self._publish(repo_id, "init", {"total_files": total_files})

    async def update_progress(
        self, repo_id: str, processed_files: int, total_files: int
    ) -> None:
        """Report real file-indexing progress, scaled into the indexing band."""
        frac = (processed_files / total_files) if total_files > 0 else 0
        percentage = _INDEX_START + frac * (_INDEX_END - _INDEX_START)

        async with self.uow_factory() as uow:
            await uow.repo_repository.update_progress(
                repo_id,
                processed_files=processed_files,
                total_files=total_files,
                percentage=percentage,
            )

        await self._publish(
            repo_id,
            "progress",
            {
                "phase": "indexing",
                "processed": processed_files,
                "total": total_files,
                "percentage": round(percentage, 2),
            },
        )

    async def update_wiki_progress(
        self, repo_id: str, done_sections: int, total_sections: int
    ) -> None:
        """Report wiki-generation progress, scaled into the wiki band.

        ``done``/``total`` are real section+subsection counts so the bar keeps
        moving during the (often long) wiki phase instead of sitting frozen.
        """
        frac = (done_sections / total_sections) if total_sections > 0 else 0
        percentage = _WIKI_START + frac * (_WIKI_END - _WIKI_START)

        async with self.uow_factory() as uow:
            await uow.repo_repository.set_progress(repo_id, percentage)

        await self._publish(
            repo_id,
            "progress",
            {
                "phase": "wiki_generating",
                "processed": done_sections,
                "total": total_sections,
                "percentage": round(percentage, 2),
            },
        )

    async def update_phase(
        self, repo_id: str, phase: str, percentage: float | None = None
    ) -> None:
        """Report a non-file pipeline milestone (cloning/scanning/finalizing/...).

        Carries a phase label and an overall percentage but no file counts, so
        the UI shows a step label instead of a misleading "X/Y files" count.
        """
        if percentage is None:
            percentage = _PHASE_PCT.get(phase, 0.0)

        async with self.uow_factory() as uow:
            await uow.repo_repository.set_progress(repo_id, percentage)

        await self._publish(
            repo_id,
            "progress",
            {"phase": phase, "percentage": round(percentage, 2)},
        )

    async def update_fingerprint(self, repo_id: str, fingerprint: dict) -> None:
        async with self.uow_factory() as uow:
            await uow.repo_repository.update_fingerprint(repo_id, fingerprint)

    async def update_status(self, repo_id: str, status: RepoStatus) -> None:
        async with self.uow_factory() as uow:
            await uow.repo_repository.update_status(repo_id, status)
        
        await self._publish(repo_id, "status", {"status": status.value})

    async def finalize(
        self,
        repo_id: str,
        status: RepoStatus,
        local_path: str,
        commit_hash: str | None = None,
    ) -> None:
        async with self.uow_factory() as uow:
            await uow.repo_repository.update_status(repo_id, status)
            await uow.repo_repository.update_local_path(repo_id, local_path)
            if commit_hash:
                await uow.repo_repository.update_commit_hash(repo_id, commit_hash)

            # Update Job Status
            job = await uow.ingestion_job_repository.latest_for_repo(repo_id)
            if job:
                await uow.ingestion_job_repository.update_status(
                    job_id=job.id,
                    status=JobStatus.completed,
                    completed_at=datetime.now(),
                )

        await self._publish(
            repo_id,
            "complete",
            {"phase": "complete", "status": status.value, "percentage": 100},
        )

    async def mark_failed(self, repo_id: str, error_message: str) -> None:
        async with self.uow_factory() as uow:
            await uow.repo_repository.update_status(
                repo_id, RepoStatus.failed, error_log=error_message
            )

        # Update Job Status
        async with self.uow_factory() as uow:
            job = await uow.ingestion_job_repository.latest_for_repo(repo_id)
            if job:
                await uow.ingestion_job_repository.update_status(
                    job_id=job.id,
                    status=JobStatus.failed,
                    error_log=error_message,
                    completed_at=datetime.now(),
                )

        await self._publish(repo_id, "error", {"error": error_message})

    async def emit_warning(self, repo_id: str, message: str) -> None:
        await self._publish(repo_id, "warning", {"message": message})

    async def transition_to_wiki_phase(
        self,
        repo_id: str,
        local_path: str,
        commit_hash: str | None = None,
    ) -> None:
        """Transition repo from indexing-complete to wiki generation phase.

        Persists local_path/commit_hash, marks ingestion job completed, updates
        repo status to wiki_generating, and publishes a wiki_start event so the
        frontend EventSource stays alive during wiki generation.

        Args:
            repo_id: Repository identifier
            local_path: Local cloned path to persist
            commit_hash: Final commit hash to persist
        """
        async with self.uow_factory() as uow:
            await uow.repo_repository.update_status(repo_id, RepoStatus.wiki_generating)
            await uow.repo_repository.set_progress(repo_id, _WIKI_START)
            await uow.repo_repository.update_local_path(repo_id, local_path)
            if commit_hash:
                await uow.repo_repository.update_commit_hash(repo_id, commit_hash)

            job = await uow.ingestion_job_repository.latest_for_repo(repo_id)
            if job:
                await uow.ingestion_job_repository.update_status(
                    job_id=job.id,
                    status=JobStatus.completed,
                    completed_at=datetime.now(),
                )

        await self._publish(
            repo_id,
            "wiki_start",
            {
                "phase": "wiki_generating",
                "status": RepoStatus.wiki_generating.value,
                "percentage": _WIKI_START,
            },
        )

    async def finalize_wiki_phase(self, repo_id: str) -> None:
        """Mark wiki generation complete, set repo to indexed, emit complete event.

        Only transitions repos that are currently in wiki_generating status.
        No-ops silently for repos already in a terminal state to prevent
        accidental status regressions.

        Args:
            repo_id: Repository identifier
        """
        async with self.uow_factory() as uow:
            repo = await uow.repo_repository.get_by_id(repo_id)
            if not repo:
                return
            # Guard: only finalise if we are in the wiki phase
            if repo.status != RepoStatus.wiki_generating.value:
                return
            await uow.repo_repository.update_status(repo_id, RepoStatus.indexed)
            await uow.repo_repository.set_progress(repo_id, 100.0)

        await self._publish(
            repo_id,
            "complete",
            {"phase": "complete", "status": RepoStatus.indexed.value, "percentage": 100},
        )

    async def cleanup_zombies(self) -> int:
        """Detect and recover repos stuck in active states after a crash.

        Indexing zombies (no global lock + active status) → failed.
        Wiki-generating zombies (no global lock) → reverted to indexed,
        because indexing already completed successfully before wiki gen started.

        Returns:
            Number of repos cleaned up
        """
        if not self.redis_service:
            return 0

        cleaned_count = 0
        async with self.uow_factory() as uow:
            active_repos = await uow.repo_repository.get_active_repos()
            if not active_repos:
                return 0

            # Force clear any stale global lock so future ingestions are not blocked forever
            await self.redis_service.delete("ingest:global_lock")

            # No global lock → any repo still in an active state is a zombie.
            # wiki_generating repos revert to indexed (indexing was ok, wiki crashed).
            # All other active statuses are failed (indexing itself crashed).
            for repo in active_repos:
                if repo.status == RepoStatus.wiki_generating.value:
                    await uow.repo_repository.update_status(
                        repo.id,
                        RepoStatus.indexed,
                        None,
                    )
                else:
                    await uow.repo_repository.update_status(
                        repo.id,
                        RepoStatus.failed,
                        "System Crash Recovery: Task was interrupted unexpectedly.",
                    )
                cleaned_count += 1

            if cleaned_count > 0:
                await uow.commit()

        return cleaned_count
