import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

type Params = Promise<{ repoId: string; version: string }>;

export async function GET(
  request: NextRequest,
  { params }: { params: Params },
) {
  const { repoId, version } = await params;
  return proxyToBackend(
    request,
    `/api/wiki/${repoId}/docs/versions/${version}`,
    { method: "GET" },
  );
}
