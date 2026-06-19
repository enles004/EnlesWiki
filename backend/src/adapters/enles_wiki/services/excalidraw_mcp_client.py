import asyncio
import json
import logging
import httpx

logger = logging.getLogger(__name__)

MCP_URL = "http://localhost:3001/mcp"
MCP_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
}


class ExcalidrawMCPClient:
    """Minimal MCP client for the excalidraw-mcp server.

    Reuses a single ``httpx.AsyncClient`` across calls to avoid
    TCP/TLS handshake overhead. The MCP ``initialize`` handshake is
    performed lazily on first use and re-run after a transport error.
    """

    def __init__(self, base_url: str = MCP_URL):
        self._base_url = base_url
        self._client: httpx.AsyncClient | None = None
        self._initialized = False
        self._init_lock = asyncio.Lock()

    async def _ensure_client(self) -> None:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=30.0)

    async def _ensure_initialized(self) -> None:
        if self._initialized:
            return
        async with self._init_lock:
            if self._initialized:
                return
            await self._ensure_client()
            assert self._client is not None
            init_body = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "enleswiki", "version": "1.0.0"},
                },
            }
            await self._client.post(
                self._base_url, headers=MCP_HEADERS, json=init_body
            )

            notif_body = {"jsonrpc": "2.0", "method": "notifications/initialized"}
            await self._client.post(
                self._base_url, headers=MCP_HEADERS, json=notif_body
            )
            self._initialized = True

    async def export_to_excalidraw(self, elements: list) -> str | None:
        """
        Upload Excalidraw elements to excalidraw.com and return shareable URL.

        Args:
            elements: List of Excalidraw element dicts

        Returns:
            Shareable https://excalidraw.com/#json=... URL or None on failure
        """
        elements_json = json.dumps(elements)

        for attempt in range(2):
            try:
                await self._ensure_initialized()
                assert self._client is not None
                return await self._call_export(self._client, elements_json)
            except (httpx.HTTPError, httpx.TransportError) as e:
                logger.warning(
                    "excalidraw-mcp export failed (attempt %d): %s", attempt + 1, e
                )
                # Force re-handshake on next attempt; the server may have
                # restarted or the persistent connection may be stale.
                self._initialized = False
                if attempt == 1:
                    return None
            except Exception as e:
                logger.warning("excalidraw-mcp export failed: %s", e)
                return None
        return None

    async def _call_export(
        self, client: httpx.AsyncClient, elements_json: str
    ) -> str | None:
        """Call export_to_excalidraw tool and extract URL from response."""
        call_body = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "export_to_excalidraw",
                "arguments": {"json": elements_json},
            },
        }
        response = await client.post(
            self._base_url, headers=MCP_HEADERS, json=call_body
        )
        response.raise_for_status()

        content_type = response.headers.get("content-type", "")
        if "text/event-stream" in content_type:
            return self._extract_url_from_sse(response.text)

        data = response.json()
        return self._extract_url_from_result(data)

    def _extract_url_from_result(self, data: dict) -> str | None:
        """Extract excalidraw.com URL from JSON-RPC result."""
        result = data.get("result", {})
        content = result.get("content", [])
        for item in content:
            if item.get("type") == "text":
                text = item.get("text", "")
                if "excalidraw.com" in text:
                    return text
        return None

    def _extract_url_from_sse(self, sse_text: str) -> str | None:
        """Extract URL from SSE response body."""
        for line in sse_text.splitlines():
            if line.startswith("data: "):
                try:
                    data = json.loads(line[6:])
                    url = self._extract_url_from_result(data)
                    if url:
                        return url
                except json.JSONDecodeError:
                    continue
        return None

    async def close(self) -> None:
        """Close the underlying HTTP client and reset state."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None
            self._initialized = False
