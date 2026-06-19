import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function GET(request: NextRequest) {
  const search = request.nextUrl.search;
  return proxyToBackend(request, `/api/admin/repos/export${search}`, {
    method: "GET",
  });
}
