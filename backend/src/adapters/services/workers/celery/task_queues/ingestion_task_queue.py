import asyncio
import logging

from src.app.enles_wiki.ingestion_pipeline import IngestionPipeline
from src.app.enles_wiki.services.usage_context import set_usage_context
from src.dependencies import get_config
from src.domain import Repo
from ..celery_worker import worker
from ..task_names import ingest_repo, process_batch, finalize_ingestion
from .email_task_queue import send_index_notification_task

logger = logging.getLogger(__name__)


async def _get_repo_owner_email(repo_id: str) -> str | None:
    """Look up the repo owner's user email by repo_id."""
    from src.dependencies import get_unit_of_work

    try:
        async with get_unit_of_work() as uow:
            repo = await uow.repo_repository.get_by_id(repo_id)
            if not repo:
                return None
            user_github_result = await uow.user_github_repository.find_by_id(
                repo.user_id
            )
            if not user_github_result.ok_value:
                return None
            user_result = await uow.user_repository.find_by_id(
                user_github_result.ok_value.user_id
            )
            if not user_result.ok_value:
                return None
            return user_result.ok_value.email
    except Exception as e:
        logger.warning(f"Failed to get repo owner email for {repo_id}: {e}")
        return None


@worker.task(
    name=ingest_repo,
    bind=True,
    queue="ingestion_queue",
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 3, "countdown": 5},
)
def ingestion_phase1_task(
    self,
    repo_dict: dict,
    github_token: str,
    incremental: bool = False,
    new_commit_hash: str | None = None,
):
    """Phase 1: Clone repo, scan files, detect project.

    Fans out parallel process_batch tasks via atomic Redis counter.
    The LAST batch to complete triggers finalize_ingestion.
    """
    config = get_config()
    repo = Repo.model_validate(repo_dict)
    repo_id = repo.id
    lock_key = f"ingest:lock:{repo_id}"

    async def _run_phase1():
        set_usage_context(user_id=repo.user_id, repo_id=repo_id)
        try:
            pipeline = IngestionPipeline(config)
            result = await pipeline.phase1_setup(
                repo=repo,
                user_id=repo.user_id,
                github_token=github_token,
                incremental=incremental,
                new_commit_hash=new_commit_hash,
            )
        except Exception as e:
            logger.error(f"phase1_setup raised: {e}")
            raise

        if result.is_err():
            raise Exception(f"Phase 1 failed: {result.err_value.message}")

        phase1 = result.ok_value
        batches = phase1.get("batches", [])

        if not batches:
            return {"status": "completed", "total_files": 0}

        try:
            from src.dependencies import get_redis_service as _r
            r_svc = _r()
            await r_svc.set(f"ingest:remaining:{repo_id}", len(batches))
            await r_svc.set(f"ingest:prog:total:{repo_id}", phase1["total_files"])
            await r_svc.set(f"ingest:state:{repo_id}:commit_hash", phase1.get("commit_hash", ""))
            await r_svc.set(f"ingest:state:{repo_id}:repo_name", phase1.get("repo_name", ""))
        except Exception as e:
            logger.error(f"Failed to initialize Redis state for repo {repo_id}: {e}")

        for batch in batches:
            process_batch_task.delay(
                batch,
                phase1["project_path"],
                repo_id,
                phase1["language"],
                phase1.get("incremental", False),
                phase1.get("commit_hash"),
            )

        logger.info(
            f"Phase 1 complete for repo {repo_id}: "
            f"{len(batches)} batches dispatched"
        )

        return {
            "status": "in_progress",
            "total_files": phase1["total_files"],
            "batches": len(batches),
            "repo_id": repo_id,
            "project_path": phase1["project_path"],
            "commit_hash": phase1.get("commit_hash"),
            "repo_name": phase1.get("repo_name", ""),
        }

    try:
        return asyncio.run(_run_phase1())
    except Exception as exc:
        import traceback
        logger.error(f"Ingestion phase 1 failed for repo {repo_id}: {exc}\n{traceback.format_exc()}")
        try:
            config = get_config()
            pipeline = IngestionPipeline(config)
            asyncio.run(pipeline._progress_service.mark_failed(repo_id, str(exc)))
        except Exception as e:
            logger.error(f"Failed to mark repo as failed: {e}")
        # Send error notification
        try:
            repo_name = repo.name or "Unknown"
            email = asyncio.run(_get_repo_owner_email(repo_id))
            if email:
                send_index_notification_task.delay(
                    email=email,
                    repo_name=repo_name,
                    status="error",
                    details=str(exc),
                )
        except Exception:
            pass
        # Release global lock so queued jobs can proceed
        try:
            from src.dependencies import get_redis_service as _r
            r_svc = _r()
            asyncio.run(r_svc.delete("ingest:global_lock"))
        except Exception:
            pass
        raise exc


@worker.task(
    name=process_batch,
    bind=True,
    queue="ingestion_queue",
    acks_late=True,
    reject_on_worker_lost=True,
)
def process_batch_task(
    self,
    batch_files: list[str],
    project_path: str,
    repo_id: str,
    language: str,
    incremental: bool = False,
    new_commit_hash: str | None = None,
):
    """Process a single batch: parse symbols, embed, and write to index.

    Runs in parallel across Celery workers (one per batch).
    The last batch to finish triggers finalize_ingestion_task.
    """
    config = get_config()
    pipeline = IngestionPipeline(config)

    async def _run_batch():
        set_usage_context(repo_id=repo_id)
        try:
            result = await pipeline.process_batch(
                batch_files=batch_files,
                project_path=project_path,
                repo_id=repo_id,
                language=language,
                incremental=incremental,
                new_commit_hash=new_commit_hash,
            )

            # Progress update using actual file counts (non-critical)
            try:
                from src.dependencies import get_redis_service as _r2
                s = _r2()
                done = await s.incr(f"ingest:prog:done:{repo_id}", len(batch_files))
                total_raw = await s.get(f"ingest:prog:total:{repo_id}")
                if total_raw:
                    total = int(total_raw)
                    await pipeline._progress_service.update_progress(
                        repo_id, int(done), total
                    )
            except Exception as e:
                logger.warning(f"Batch progress publish failed: {e}")

            return result
        finally:
            try:
                from src.dependencies import get_redis_service as _r
                svc = _r()
                remaining = await svc.decr(f"ingest:remaining:{repo_id}")
                if remaining <= 0:
                    commit_hash = await svc.get(f"ingest:state:{repo_id}:commit_hash")
                    repo_name = await svc.get(f"ingest:state:{repo_id}:repo_name")
                    finalize_ingestion_task.delay(
                        repo_id, project_path, commit_hash or None, repo_name or "",
                    )
                    await svc.delete(f"ingest:state:{repo_id}:commit_hash")
                    await svc.delete(f"ingest:state:{repo_id}:repo_name")
                    await svc.delete(f"ingest:remaining:{repo_id}")
            except Exception as e:
                logger.warning(f"Remaining counter update failed: {e}")

            # Close async clients within this loop so httpx doesn't try to close
            # its pool on a dead loop ("Event loop is closed").
            await pipeline.aclose()

    try:
        result = asyncio.run(_run_batch())
        logger.info(
            f"Batch processed for repo {repo_id}: "
            f"{result.get('symbols_indexed', 0)} symbols"
        )
        return result
    except Exception as exc:
        logger.error(f"Batch processing failed for repo {repo_id}: {exc}")
        try:
            asyncio.run(pipeline._progress_service.mark_failed(repo_id, str(exc)))
        except Exception as e:
            logger.error(f"Failed to mark repo as failed: {e}")
        raise exc


@worker.task(
    name=finalize_ingestion,
    bind=True,
    queue="ingestion_queue",
)
def finalize_ingestion_task(
    self,
    repo_id: str,
    project_path: str,
    commit_hash: str | None = None,
    repo_name: str = "",
):
    """Phase 3: Build relationships, store metadata, finalize.

    Called ONCE after ALL parallel batch tasks complete.
    Runs post-processing that requires the full symbol graph.
    """
    config = get_config()
    pipeline = IngestionPipeline(config)

    async def _run_finalize():
        set_usage_context(repo_id=repo_id)
        await pipeline.phase3_finalize(
            repo_id=repo_id,
            project_path=project_path,
            commit_hash=commit_hash,
            repo_name=repo_name,
        )

        try:
            from src.dependencies import get_redis_service as _r
            r_svc = _r()
            await r_svc.delete(f"ingest:prog:total:{repo_id}")
            await r_svc.delete(f"ingest:prog:done:{repo_id}")
        except Exception:
            pass

        logger.info(f"Ingestion complete for repo {repo_id}")

        # Send success email notification
        email = await _get_repo_owner_email(repo_id)
        if email:
            send_index_notification_task.delay(
                email=email,
                repo_name=repo_name or "Unknown",
                status="success",
                details="Indexing completed successfully.",
            )

        # Wiki generation is triggered inside phase3_finalize (via _trigger_wiki_docs)
        # so we do NOT trigger it again here to avoid duplicate runs.

    try:
        asyncio.run(_run_finalize())
        return {
            "status": "completed",
            "repo_id": repo_id,
        }
    except Exception as exc:
        logger.error(f"Finalization failed for repo {repo_id}: {exc}")
        try:
            asyncio.run(pipeline._progress_service.mark_failed(repo_id, str(exc)))
        except Exception as e:
            logger.error(f"Failed to mark repo as failed: {e}")
        try:
            email = asyncio.run(_get_repo_owner_email(repo_id))
            if email:
                send_index_notification_task.delay(
                    email=email,
                    repo_name=repo_name or "Unknown",
                    status="error",
                    details=str(exc),
                )
        except Exception:
            pass
        raise exc
    finally:
        # Release global lock and dispatch the next queued job. Everything runs
        # inside ONE event loop with a redis client created inside it — reusing
        # a client across multiple asyncio.run() calls raised "Event loop is
        # closed" and left the lock dangling, blocking future indexes.
        async def _release_and_dispatch():
            from src.dependencies import get_redis_service as _r
            r_svc = _r()
            await r_svc.delete("ingest:global_lock")

            next_job_raw = await r_svc.lpop("ingest:queue")
            if not next_job_raw:
                return
            import json
            next_job = json.loads(next_job_raw)
            from src.dependencies import get_index_repo_use_case
            from src.app.use_cases.repos.index_repo import IndexRepoCommand
            uc = get_index_repo_use_case()
            await uc.execute(
                IndexRepoCommand(
                    user_id=next_job["user_id"],
                    repo_id=next_job["repo_id"],
                    force=next_job.get("force", False),
                )
            )

        try:
            asyncio.run(_release_and_dispatch())
        except Exception as e:
            logger.error(f"Failed to release global lock / dispatch next job: {e}")
