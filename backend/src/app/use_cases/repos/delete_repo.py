from dataclasses import dataclass
import logging
from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork


import shutil
import os
from src.app.enles_wiki.vector import Vector
from src.app.enles_wiki.graph import Graph


logger = logging.getLogger(__name__)

@dataclass
class DeleteRepoCommand:
    user_id: str
    repo_id: str


@dataclass
class DeleteRepoResult:
    repo_id: str


class DeleteRepoUseCase:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        vector_storage: Vector,
        graph_storage: Graph,
        wiki_doc_repository=None,
        wiki_doc_version_repository=None,
    ):
        self.unit_of_work = unit_of_work
        self.vector_storage = vector_storage
        self.graph_storage = graph_storage
        self.wiki_doc_repository = wiki_doc_repository
        self.wiki_doc_version_repository = wiki_doc_version_repository

    async def execute(
        self, command: DeleteRepoCommand
    ) -> Result[DeleteRepoResult, Error]:
        async with self.unit_of_work as uow:
            user_github_result = await uow.user_github_repository.find_by_user_id(
                command.user_id
            )

            if user_github_result.is_err():
                return Return.err(user_github_result.err_value)

            user_github = user_github_result.ok_value
            if not user_github:
                return Return.err(
                    Error(
                        code="user_github_not_linked",
                        message="User has not linked GitHub account",
                    )
                )

            repo = await uow.repo_repository.get_by_id(command.repo_id, user_github.id)
            if not repo:
                return Return.err(
                    Error(
                        code="repo_not_found",
                        message="Repository not found",
                        reason=f"Repo {command.repo_id} not found",
                    )
                )

            # 1. Cleanup Vector Storage (Delete collection)
            try:
                collection_name = f"repo_{repo.id}"
                await self.vector_storage.delete_collection(collection_name)
            except Exception as e:
                logger.error(f"Error cleaning up vector storage: {e}")

            # 2. Cleanup Graph Storage (Delete nodes with project_id)
            try:
                await self.graph_storage.delete_project(str(repo.id))
            except Exception as e:
                logger.error(f"Error cleaning up graph storage: {e}")

            # 3. Cleanup Local Files
            if repo.local_path and os.path.exists(repo.local_path):
                try:
                    shutil.rmtree(repo.local_path, ignore_errors=True)
                except Exception as e:
                    logger.error(f"Error cleaning up local files: {e}")

            # 4. Cleanup MongoDB documents (wiki docs, versions, chat, graphs).
            #    Best-effort per store so one failure can't abort the rest.
            repo_id_str = str(repo.id)

            if self.wiki_doc_repository:
                try:
                    await self.wiki_doc_repository.delete_by_repo_id(repo_id_str)
                except Exception as e:
                    logger.error(f"Error cleaning up wiki docs: {e}")

            if self.wiki_doc_version_repository:
                try:
                    await self.wiki_doc_version_repository.delete_by_repo_id(repo_id_str)
                except Exception as e:
                    logger.error(f"Error cleaning up wiki doc versions: {e}")

            try:
                session_ids = await uow.chat_history_repository.delete_sessions_by_repo(
                    repo_id_str
                )
                if session_ids:
                    await uow.session_graph_repository.delete_by_session_ids(session_ids)
            except Exception as e:
                logger.error(f"Error cleaning up chat sessions / session graphs: {e}")

            # 5. Cleanup relational database entries
            await uow.ingestion_job_repository.delete_by_repo(repo.id)
            await uow.repo_repository.delete_by_id(repo.id, user_github.id)

        return Return.ok(DeleteRepoResult(repo_id=command.repo_id))
