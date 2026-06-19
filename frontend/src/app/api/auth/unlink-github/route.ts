import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function DELETE(request: NextRequest) {
      return proxyToBackend(request, "/api/auth/unlink-github", {
            method: "DELETE",
      });
}
