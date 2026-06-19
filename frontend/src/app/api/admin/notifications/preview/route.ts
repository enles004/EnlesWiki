import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function POST(request: NextRequest) {
  return proxyToBackend(request, `/api/admin/notifications/preview`, {
    method: "POST",
  });
}
