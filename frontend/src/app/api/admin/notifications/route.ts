import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function POST(request: NextRequest) {
  return proxyToBackend(request, `/api/admin/notifications`, {
    method: "POST",
  });
}

export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams;
  return proxyToBackend(request, `/api/admin/notifications?${searchParams.toString()}`, {
    method: "GET",
  });
}
