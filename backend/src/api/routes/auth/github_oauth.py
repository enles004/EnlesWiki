import logging
from urllib.parse import quote
from fastapi import APIRouter, Depends, Query
from fastapi.responses import RedirectResponse

from src.api.auth import get_current_user_id
from src.app.use_cases.auth.link_github_account_via_oauth import (
    LinkGithubAccountViaOAuthUseCase,
    LinkGithubAccountViaOAuthCommand,
)
from src.dependencies import get_unit_of_work, get_github_service, get_config
from src.app.services.github import GitHub

router = APIRouter()

logger = logging.getLogger(__name__)


@router.get("/auth/github")
async def github_oauth_authorize(
    user_id=Depends(get_current_user_id),
    config=Depends(get_config),
    return_url: str = Query("/settings"),
):
    """Redirect to GitHub OAuth authorize page."""
    client_id = config.github.client_id
    redirect_uri = config.github.redirect_uri
    scope = "user:email,repo,read:org"
    state = f"{user_id}|{return_url}"

    github_auth_url = (
        f"https://github.com/login/oauth/authorize"
        f"?client_id={client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope={scope}"
        f"&state={state}"
        f"&prompt=select_account"
    )

    return RedirectResponse(url=github_auth_url)


@router.get("/auth/github/callback")
async def github_oauth_callback(
    code: str = Query(...),
    state: str = Query(...),
    config=Depends(get_config),
    unit_of_work=Depends(get_unit_of_work),
    github_service: GitHub = Depends(get_github_service),
):
    """Handle GitHub OAuth callback — exchange code for token and link account."""
    # Parse state: "user_id|return_url"
    state_parts = state.split("|", 1)
    user_id = state_parts[0]
    return_url = state_parts[1] if len(state_parts) > 1 else "/settings"

    frontend_url = (
        config.api.cors_origins[0]
        if config.api.cors_origins
        else "http://localhost:3000"
    )

    command = LinkGithubAccountViaOAuthCommand(user_id=user_id, code=code)
    use_case = LinkGithubAccountViaOAuthUseCase(unit_of_work, github_service)
    result = await use_case.execute(command)

    if result.is_err():
        error = result.err_value
        logger.warning(f"Failed to link GitHub account via OAuth: {error}")
        error_message = quote(error.message or "Failed to connect GitHub account")
        return RedirectResponse(
            url=f"{frontend_url}{return_url}?github=error&error_message={error_message}"
        )

    return RedirectResponse(url=f"{frontend_url}{return_url}?github=connected")
