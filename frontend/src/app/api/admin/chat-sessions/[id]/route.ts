import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function GET(
  request: NextRequest,
  context: { params: Promise<{ id: string }> }
) {
  const { id } = await context.params;
  return proxyToBackend(request, `/api/admin/chat-sessions/${id}`, {
    method: "GET",
  });
}

export async function DELETE(
  request: NextRequest,
  context: { params: Promise<{ id: string }> }
) {
  const { id } = await context.params;
  return proxyToBackend(request, `/api/admin/chat-sessions/${id}`, {
    method: "DELETE",
  });
}
