import { NextRequest } from "next/server";
import { getQueryParams, proxyToBackend } from "@/libs/api/backend-proxy";

type Params = Promise<{ id: string }>;

export async function GET(
      request: NextRequest,
      { params }: { params: Params },
) {
      const { id } = await params;
      const queryParams = getQueryParams(request);
      return proxyToBackend(request, `/api/chat/sessions/${id}`, {
            method: "GET",
            params: queryParams,
      });
}

export async function DELETE(
      request: NextRequest,
      { params }: { params: Params },
) {
      const { id } = await params;
      return proxyToBackend(request, `/api/chat/sessions/${id}`, {
            method: "DELETE",
      });
}
