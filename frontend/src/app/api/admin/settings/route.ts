import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function GET(request: NextRequest) {
  return proxyToBackend(request, `/api/admin/settings`, {
    method: "GET",
  });
}

export async function PUT(request: NextRequest) {
  return proxyToBackend(request, `/api/admin/settings`, {
    method: "PUT",
  });
}
