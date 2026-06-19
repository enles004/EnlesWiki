import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function POST(request: NextRequest) {
      return proxyToBackend(request, "/api/repos/add-from-github", {
            method: "POST",
      });
}
