import { NextRequest } from "next/server";
import { proxyToBackend, getQueryParams } from "@/libs/api/backend-proxy";

export async function GET(request: NextRequest) {
  const params = getQueryParams(request);
  return proxyToBackend(request, "/api/auth/github", {
    method: "GET",
    params,
  });
}
