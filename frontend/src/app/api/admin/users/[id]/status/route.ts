import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function PUT(
      request: NextRequest,
      context: { params: Promise<{ id: string }> }
) {
      const { id } = await context.params;
      return proxyToBackend(request, `/api/admin/users/${id}/status`, {
            method: "PUT",
      });
}
