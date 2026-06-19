import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function GET(request: NextRequest) {
      return proxyToBackend(request, "/api/github/repos", {
            method: "GET",
      });
}
