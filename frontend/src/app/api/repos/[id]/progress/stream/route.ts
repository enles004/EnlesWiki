import { NextRequest } from "next/server";

const BACKEND_BASE_URL =
  process.env.BACKEND_API_URL || process.env.NEXT_PUBLIC_API_BASE_URL;

type Params = Promise<{ id: string }>;

/**
 * SSE streaming proxy for repository ingestion & wiki generation progress.
 *
 * Unlike the standard proxyToBackend helper (which buffers the full response),
 * this handler pipes the backend SSE stream directly to the client so
 * text/event-stream events arrive in real-time.
 *
 * Backend endpoint: GET /api/repos/{id}/progress/stream
 * Channel         : Redis pub/sub  repo_progress:{id}
 * Event types     : init | progress | status | wiki_start | wiki_planning |
 *                   wiki_generating | complete | error
 */
export async function GET(
  request: NextRequest,
  { params }: { params: Params },
) {
  const { id } = await params;

  if (!BACKEND_BASE_URL) {
    return new Response(
      `event: error\ndata: ${JSON.stringify({ message: "Backend URL not configured" })}\n\n`,
      {
        status: 500,
        headers: { "Content-Type": "text/event-stream" },
      },
    );
  }

  const backendUrl = `${BACKEND_BASE_URL}/api/repos/${id}/progress/stream`;

  const headers: Record<string, string> = {};
  const cookie = request.headers.get("cookie");
  if (cookie) {
    headers["Cookie"] = cookie;
  }

  let backendResponse: Response;
  try {
    backendResponse = await fetch(backendUrl, {
      headers,
      // Forward the client's abort signal so the backend subscription is
      // cleaned up when the browser tab closes or the component unmounts.
      signal: request.signal,
    });
  } catch (err) {
    const msg = err instanceof Error ? err.message : "Connection failed";
    return new Response(
      `event: error\ndata: ${JSON.stringify({ message: msg })}\n\n`,
      {
        status: 502,
        headers: { "Content-Type": "text/event-stream" },
      },
    );
  }

  if (!backendResponse.body) {
    return new Response(
      `event: error\ndata: ${JSON.stringify({ message: "Empty stream" })}\n\n`,
      { status: 502, headers: { "Content-Type": "text/event-stream" } },
    );
  }

  // Explicitly pump the backend stream chunk-by-chunk so each SSE event is
  // flushed to the browser immediately instead of being buffered.
  const reader = backendResponse.body.getReader();
  const stream = new ReadableStream<Uint8Array>({
    async pull(controller) {
      try {
        const { done, value } = await reader.read();
        if (done) {
          controller.close();
          return;
        }
        controller.enqueue(value);
      } catch {
        controller.close();
      }
    },
    cancel(reason) {
      reader.cancel(reason).catch(() => {});
    },
  });

  return new Response(stream, {
    status: backendResponse.status,
    headers: {
      "Content-Type": "text/event-stream; charset=utf-8",
      "Cache-Control": "no-cache, no-transform",
      Connection: "keep-alive",
      "X-Accel-Buffering": "no",
    },
  });
}

// Force dynamic rendering — this route must never be statically generated.
export const dynamic = "force-dynamic";
