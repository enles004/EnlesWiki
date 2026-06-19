import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

type Params = Promise<{ repoId: string }>;

export async function POST(
  request: NextRequest,
  { params }: { params: Params },
) {
  const { repoId } = await params;
  return proxyToBackend(request, `/api/wiki/${repoId}/docs/generate`, { method: "POST" });
}
