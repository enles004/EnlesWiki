import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

type Params = Promise<{ sessionId: string }>;

export async function GET(
      request: NextRequest,
      { params }: { params: Params },
) {
      const { sessionId } = await params;
      return proxyToBackend(request, `/api/chat/messages/${sessionId}`, {
            method: "GET",
      });
}
