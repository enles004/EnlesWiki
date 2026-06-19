import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function POST(request: NextRequest) {
      return proxyToBackend(request, "/api/auth/link-github", {
            method: "POST",
      });
}
