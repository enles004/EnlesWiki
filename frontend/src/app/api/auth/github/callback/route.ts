import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function GET(request: NextRequest) {
      const url = new URL(request.url);
      const code = url.searchParams.get("code") || "";
      const state = url.searchParams.get("state") || "";
      const backendUrl = `/api/auth/github/callback?code=${encodeURIComponent(code)}&state=${encodeURIComponent(state)}`;
      return proxyToBackend(request, backendUrl, {
            method: "GET",
      });
}
