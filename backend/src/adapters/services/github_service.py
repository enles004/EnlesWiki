import logging
import os
import shutil
from pathlib import Path

from git import Repo as GitRepo

from libs.result import Result, Return, Error, Ok, Err
from src.adapters.services.http_client import HTTPClient
from src.app.services.github import GitHub, GitHubUserInfo

logger = logging.getLogger(__name__)


OAUTH_ACCESS_TOKEN_URL = "https://github.com/login/oauth/access_token"


class GitHubService(GitHub):
    def __init__(
        self,
        github_client: HTTPClient,
        storage_path: str,
        oauth_client_id: str = "",
        oauth_client_secret: str = "",
    ):
        self._github_client = github_client
        self._storage_path = Path(storage_path)
        self._oauth_client_id = oauth_client_id
        self._oauth_client_secret = oauth_client_secret

    async def exchange_oauth_code(self, code: str) -> Result[str, Error]:
        """
        Exchange an OAuth authorization code for an access token.

        Args:
            code: The authorization code returned by GitHub's OAuth redirect

        Returns:
            Result containing the access token string or an Error
        """
        async with self._github_client as git:
            # Absolute URL overrides the client's api.github.com base URL
            response = await git.post(
                endpoint=OAUTH_ACCESS_TOKEN_URL,
                body={
                    "client_id": self._oauth_client_id,
                    "client_secret": self._oauth_client_secret,
                    "code": code,
                },
                headers={"Accept": "application/json"},
            )

            if response.is_err():
                err = response.err_value
                logger.warning(f"GitHub OAuth token exchange failed: {err.message}")
                return Return.err(err)

            token_data = response.ok_value.json()
            access_token = token_data.get("access_token")
            if not access_token:
                # GitHub returns 200 with an error payload for bad/expired codes
                logger.warning(f"GitHub OAuth token exchange failed: {token_data}")
                return Return.err(
                    Error(
                        code="github_oauth_exchange_failed",
                        message="Failed to exchange OAuth code for access token",
                        reason=token_data.get("error_description")
                        or token_data.get("error")
                        or "No access token in GitHub response",
                    )
                )

            return Return.ok(access_token)

    async def clone(
        self, token: str, repo_full_name: str, branch: str = "main"
    ) -> Result[str, Error]:
        try:
            repo_name = repo_full_name.replace("/", "_")
            destination_path = self._storage_path / repo_name

            if not self._storage_path.exists():
                os.makedirs(self._storage_path, exist_ok=True)

            git_url = f"https://{token}@github.com/{repo_full_name}.git"

            if os.path.exists(destination_path):
                logger.info(
                    f"Repository directory already exists: {destination_path}. Syncing..."
                )
                try:
                    git_repo = GitRepo(str(destination_path))
                    # Ensure the remote is correct (token might have changed)
                    if "origin" in git_repo.remotes:
                        git_repo.remotes.origin.set_url(git_url)
                    else:
                        git_repo.create_remote("origin", git_url)

                    git_repo.remotes.origin.fetch()
                    git_repo.git.checkout(branch)
                    git_repo.remotes.origin.pull(branch)
                    logger.info("Repository synced successfully.")
                except Exception as e:
                    logger.warning(
                        f"Failed to sync existing repo, falling back to fresh clone: {e}"
                    )
                    shutil.rmtree(destination_path, ignore_errors=True)
                    git_repo = GitRepo.clone_from(
                        git_url, str(destination_path), branch=branch
                    )
            else:
                logger.info(
                    f"Cloning repository: {repo_full_name} to {destination_path}"
                )
                git_repo = GitRepo.clone_from(
                    git_url, str(destination_path), branch=branch
                )

            commit_hash = git_repo.head.commit.hexsha
            logger.info(f"Repository ready, commit: {commit_hash}")

            return Return.ok(str(destination_path))

        except Exception as e:
            logger.error(f"Clone/Sync failed for {repo_full_name}: {e}")
            return Err(Error(message=str(e), code="clone_failed"))

    async def get_diff(
        self, path: str, old_hash: str, new_hash: str
    ) -> Result[tuple[list[str], list[str]], Error]:
        try:
            git_repo = GitRepo(path)
            # git diff --name-status old new
            diff_text = git_repo.git.diff("--name-status", old_hash, new_hash)
            lines = diff_text.splitlines()

            modified = []
            deleted = []

            for line in lines:
                parts = line.split(maxsplit=1)
                if len(parts) < 2:
                    continue
                status, file_path = parts[0], parts[1]

                if status.startswith("D"):
                    deleted.append(file_path)
                else:
                    modified.append(file_path)

            return Return.ok((modified, deleted))
        except Exception as e:
            logger.error(f"Failed to get git diff: {e}")
            return Err(Error(message=str(e), code="git_diff_failed"))

    async def get_current_hash(self, path: str) -> Result[str, Error]:
        try:
            git_repo = GitRepo(path)
            return Return.ok(git_repo.head.commit.hexsha)
        except Exception as e:
            logger.error(f"Failed to get current hash: {e}")
            return Err(Error(message=str(e), code="git_hash_failed"))

    async def verify_token_and_get_user(
        self, token: str
    ) -> Result[GitHubUserInfo | None, Error]:
        async with self._github_client as git:
            response = await git.get(
                endpoint="/user", headers={"Authorization": f"token {token}"}
            )

            if response.is_err():
                err = response.err_value
                logger.warning(f"GitHub API error: {err.message}")
                return Return.err(err)

            res = response.ok_value
            user_data = res.json()
            username = user_data.get("login")
            user_id = user_data.get("id")

            if not username or not user_id:
                logger.warning("GitHub API response missing required fields")
                return Return.err(
                    Error(
                        code="invalid_github_response",
                        message="Invalid response from GitHub API",
                        reason="Missing username or user ID",
                    )
                )

            email = user_data.get("email")
            if not email:
                emails_response = await git.get(
                    "/user/emails",
                    headers={"Authorization": f"token {token}"},
                )
                if emails_response.is_err():
                    err = emails_response.err_value
                    logger.warning(f"GitHub API error fetching emails: {err.message}")
                    return Return.err(err)
                emails_response = emails_response.ok_value
                emails_data = emails_response.json()
                primary_email = next(
                    (e.get("email") for e in emails_data if e.get("primary")),
                    None,
                )
                if primary_email:
                    email = primary_email

            return Return.ok(
                GitHubUserInfo(
                    username=username,
                    email=email,
                    id=user_id,
                )
            )

    async def get_all_repositories(self, token: str) -> Result[list[dict], Error]:
        all_repos: list[dict] = []
        page = 1

        async with self._github_client as git:
            while True:
                result = await git.get(
                    endpoint="/user/repos",
                    headers={"Authorization": f"token {token}"},
                    params={
                        "per_page": 100,
                        "page": page,
                        "type": "all",
                        "sort": "full_name",
                    },
                )

                if result.is_err():
                    err = result.err_value
                    logger.warning(f"GitHub API error at page {page}: {err.message}")
                    if all_repos:
                        logger.info(
                            f"Returning {len(all_repos)} repos fetched before error"
                        )
                        break
                    return Err(err)

                res = result.ok_value
                repos = res.json()
                if not repos:
                    break

                all_repos.extend(repos)
                page += 1

                # Check for next page via Link header
                links = res.links
                if "next" not in links:
                    break

        return Return.ok(all_repos)

    async def get_repository(
        self, token: str, repo_full_name: str
    ) -> Result[dict, Error]:
        async with self._github_client as git:
            response = await git.get(
                endpoint=f"/repos/{repo_full_name}",
                headers={"Authorization": f"token {token}"},
            )

            if response.is_err():
                err = response.err_value
                logger.warning(f"GitHub API returned status {err.code}: {err.message}")
                return Err(err)
            return Return.ok(response.ok_value.json())

    async def get_latest_remote_hash(
        self, token: str, repo_full_name: str, branch: str = "main"
    ) -> Result[str, Error]:
        async with self._github_client as git:
            response = await git.get(
                endpoint=f"/repos/{repo_full_name}/commits/{branch}",
                headers={
                    "Authorization": f"token {token}",
                    "Accept": "application/vnd.github.sha",
                },
            )

            if response.is_err():
                err = response.err_value
                logger.warning(f"GitHub API error for hash retrieval: {err.message}")
                return Err(err)

            # With application/vnd.github.sha, the body is just the hash string
            commit_hash = response.ok_value.text.strip()
            return Return.ok(commit_hash)

    async def get_file_contents(
        self, token: str, repo_full_name: str, file_path: str, ref: str = "main"
    ) -> Result[str, Error]:
        """Fetch raw file contents from a GitHub repository.

        Args:
            token: GitHub access token
            repo_full_name: Repository full name (owner/repo)
            file_path: Path to the file within the repository
            ref: Git reference (branch/tag/commit), defaults to "main"

        Returns:
            Result containing the raw file content or an Error
        """
        try:
            async with self._github_client as git:
                response = await git.get(
                    endpoint=f"/repos/{repo_full_name}/contents/{file_path}",
                    headers={
                        "Authorization": f"token {token}",
                        "Accept": "application/vnd.github.v3.raw",
                    },
                    params={"ref": ref},
                )

                if response.is_err():
                    err = response.err_value
                    if err.code == "404":
                        return Err(
                            Error(
                                code="file_not_found",
                                message=f"File {file_path} not found in {repo_full_name}",
                                reason="Not Found",
                            )
                        )
                    return Err(err)

                content = response.ok_value.text
                return Return.ok(content)
        except Exception as e:
            logger.warning(f"Failed to fetch file {file_path}: {e}")
            return Err(
                Error(
                    code="file_fetch_failed",
                    message=f"Failed to fetch {file_path}: {str(e)}",
                    reason="Internal Error",
                )
            )
