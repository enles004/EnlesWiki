import { NextRequest, NextResponse } from "next/server";

const BACKEND_BASE_URL =
      process.env.BACKEND_API_URL || process.env.NEXT_PUBLIC_API_BASE_URL;

export async function POST(request: NextRequest) {
      if (!BACKEND_BASE_URL) {
            return NextResponse.json(
                  { message: "Backend URL is not configured" },
                  { status: 500 }
            );
      }

      const body = await request.text();

      const headers: Record<string, string> = {
            "Content-Type": "application/json",
      };

      const cookieHeader = request.headers.get("cookie");
      if (cookieHeader) {
            headers["Cookie"] = cookieHeader;
      }

      const backendRes = await fetch(`${BACKEND_BASE_URL}/api/chat/answer`, {
            method: "POST",
            headers,
            body,
            credentials: "include",
            // Forward the client's abort signal so pressing stop disconnects
            // the backend too — otherwise generation keeps running server-side
            // and the full answer still gets persisted to history.
            signal: request.signal,
      });

      if (!backendRes.ok) {
            const errorData = await backendRes.text();
            return NextResponse.json(
                  { message: errorData },
                  { status: backendRes.status }
            );
      }

      const contentType = backendRes.headers.get("content-type") || "";
      if (contentType.includes("text/event-stream")) {
            // Pass the body through directly: downstream cancellation then
            // propagates to the backend fetch instead of pumping it to the end.
            return new Response(backendRes.body, {
                  headers: {
                        "Content-Type": "text/event-stream",
                        "Cache-Control": "no-cache, no-transform",
                        Connection: "keep-alive",
                        "X-Accel-Buffering": "no",
                  },
            });
      }

      const data = await backendRes.json();
      return NextResponse.json(data, { status: backendRes.status });
}
