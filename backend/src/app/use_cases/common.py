from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork


async def validate_repo_access(
    user_id: str,
    repo_id: str,
    uow: UnitOfWork,
) -> Result[None, Error]:
    user_github_result = await uow.user_github_repository.find_by_user_id(user_id)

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

    repo = await uow.repo_repository.get_by_id(repo_id, user_github.id)
    if not repo:
        return Return.err(
            Error(
                code="repo_access_denied",
                message="You do not have access to this repository",
            )
        )

    return Return.ok(None)
