import asyncio
import logging

import httpx
from httpx import AsyncClient

from libs.result import Return, Error
from src.app.services.http import HTTP

logger = logging.getLogger(__name__)


class HTTPClient(HTTP):
    def __init__(self, base_url: str, timeout: int):
        self._base_url = base_url
        self._timeout = timeout

    async def __aenter__(self):
        self._client = AsyncClient(base_url=self._base_url, timeout=self._timeout)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        try:
            await self._client.aclose()
        except RuntimeError:
            pass

    async def _request(
        self,
        method: str,
        endpoint: str,
        body: dict | None = None,
        params: dict | None = None,
        headers: dict | None = None,
    ):
        try:
            res = await self._client.request(
                method=method,
                url=endpoint,
                json=body,
                params=params,
                headers=headers,
            )

            res.raise_for_status()
            return Return.ok(res)

        except httpx.TimeoutException:
            logger.error("GitHub API request timed out")
            return Return.err(
                Error(
                    code="github_api_timeout",
                    message="GitHub API request timed out",
                    reason="The request to GitHub API exceeded the timeout limit",
                )
            )
        except httpx.HTTPStatusError as e:
            logger.error(
                f"GitHub API returned error status {e.response.status_code}: {e.response.text}"
            )
            return Return.err(
                Error(
                    code=str(e.response.status_code),
                    message=e.response.text[:500],
                    reason=f"Status code: {e.response.status_code}, Response: {e.response.text[:500]}",
                )
            )

        except httpx.RequestError as e:
            logger.error(f"API request failed: {str(e)}")
            return Return.err(
                Error(
                    code="api_request_error",
                    message="API request failed",
                    reason=str(e),
                )
            )
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            return Return.err(
                Error(
                    code="unexpected_error",
                    message="Unexpected error",
                    reason=str(e),
                )
            )

    async def get(
        self, endpoint: str, params: dict | None = None, headers: dict | None = None
    ):
        response = await self._request("GET", endpoint, params=params, headers=headers)
        return response

    async def post(
        self,
        endpoint: str,
        body: dict | None = None,
        params: dict | None = None,
        headers: dict | None = None,
    ):
        response = await self._request(
            "POST",
            endpoint,
            body=body,
            params=params,
            headers=headers,
        )
        return response
