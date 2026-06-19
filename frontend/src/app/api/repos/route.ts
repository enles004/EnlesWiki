import { NextRequest } from "next/server";
import { proxyToBackend, getQueryParams } from "@/libs/api/backend-proxy";

export async function GET(request: NextRequest) {
      return proxyToBackend(request, "/api/repos", {
            method: "GET",
      });
}

export async function POST(request: NextRequest) {
      return proxyToBackend(request, "/api/repos", {
            method: "POST",
            params: getQueryParams(request),
      });
}

