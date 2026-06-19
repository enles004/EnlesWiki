import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

type Params = Promise<{ id: string }>;

export async function GET(
      request: NextRequest,
      { params }: { params: Params },
) {
      const { id } = await params;
      return proxyToBackend(request, `/api/repos/${id}`, {
            method: "GET",
      });
}

export async function DELETE(
      request: NextRequest,
      { params }: { params: Params },
) {
      const { id } = await params;
      return proxyToBackend(request, `/api/repos/${id}`, {
            method: "DELETE",
      });
}
