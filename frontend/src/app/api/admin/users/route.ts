import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function GET(request: NextRequest) {
      const search = request.nextUrl.search;
      return proxyToBackend(request, `/api/admin/users${search}`, {
            method: "GET",
      });
}

export async function POST(request: NextRequest) {
      return proxyToBackend(request, "/api/admin/users", {
            method: "POST",
      });
}
