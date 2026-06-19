from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from libs.result import Return, Error
from src.app.use_cases.auth.link_github_account import LinkGithubAccountResult
from src.app.use_cases.auth.link_github_account_via_oauth import (
    LinkGithubAccountViaOAuthUseCase,
    LinkGithubAccountViaOAuthCommand,
)
from src.adapters.services.github_service import GitHubService


def _make_use_case(github_service):
    unit_of_work = MagicMock()
    return LinkGithubAccountViaOAuthUseCase(unit_of_work, github_service)


async def test_oauth_link_exchanges_code_then_links_account():
    github_service = MagicMock()
    github_service.exchange_oauth_code = AsyncMock(
        return_value=Return.ok("gho_test_token")
    )

    use_case = _make_use_case(github_service)
    link_result = LinkGithubAccountResult(user_github=MagicMock())
    use_case.link_use_case = MagicMock()
    use_case.link_use_case.execute = AsyncMock(return_value=Return.ok(link_result))

    command = LinkGithubAccountViaOAuthCommand(user_id="user-1", code="oauth-code")
    result = await use_case.execute(command)

    assert result.is_ok()
    github_service.exchange_oauth_code.assert_awaited_once_with("oauth-code")
    inner_command = use_case.link_use_case.execute.await_args.args[0]
    assert inner_command.user_id == "user-1"
    assert inner_command.github_token == "gho_test_token"


async def test_oauth_link_returns_error_when_exchange_fails():
    github_service = MagicMock()
    exchange_error = Error(
        code="github_oauth_exchange_failed",
        message="Failed to exchange OAuth code for access token",
        reason="bad_verification_code",
    )
    github_service.exchange_oauth_code = AsyncMock(
        return_value=Return.err(exchange_error)
    )

    use_case = _make_use_case(github_service)
    use_case.link_use_case = MagicMock()
    use_case.link_use_case.execute = AsyncMock()

    command = LinkGithubAccountViaOAuthCommand(user_id="user-1", code="bad-code")
    result = await use_case.execute(command)

    assert result.is_err()
    assert result.err_value.code == "github_oauth_exchange_failed"
    use_case.link_use_case.execute.assert_not_awaited()


def _make_github_service(http_client):
    return GitHubService(
        github_client=http_client,
        storage_path="/tmp/repos",
        oauth_client_id="client-id",
        oauth_client_secret="client-secret",
    )


def _make_http_client(post_result):
    http_client = MagicMock()
    http_client.__aenter__ = AsyncMock(return_value=http_client)
    http_client.__aexit__ = AsyncMock(return_value=None)
    http_client.post = AsyncMock(return_value=post_result)
    return http_client


async def test_exchange_oauth_code_returns_token():
    response = MagicMock()
    response.json.return_value = {"access_token": "gho_abc123"}
    http_client = _make_http_client(Return.ok(response))

    service = _make_github_service(http_client)
    result = await service.exchange_oauth_code("oauth-code")

    assert result.is_ok()
    assert result.ok_value == "gho_abc123"
    body = http_client.post.await_args.kwargs["body"]
    assert body == {
        "client_id": "client-id",
        "client_secret": "client-secret",
        "code": "oauth-code",
    }


async def test_exchange_oauth_code_errors_on_error_payload():
    # GitHub returns HTTP 200 with an error body for bad/expired codes
    response = MagicMock()
    response.json.return_value = {
        "error": "bad_verification_code",
        "error_description": "The code passed is incorrect or expired.",
    }
    http_client = _make_http_client(Return.ok(response))

    service = _make_github_service(http_client)
    result = await service.exchange_oauth_code("expired-code")

    assert result.is_err()
    assert result.err_value.code == "github_oauth_exchange_failed"
    assert "incorrect or expired" in result.err_value.reason


async def test_exchange_oauth_code_propagates_http_error():
    http_error = Error(
        code="github_api_timeout",
        message="GitHub API request timed out",
        reason="timeout",
    )
    http_client = _make_http_client(Return.err(http_error))

    service = _make_github_service(http_client)
    result = await service.exchange_oauth_code("oauth-code")

    assert result.is_err()
    assert result.err_value.code == "github_api_timeout"
