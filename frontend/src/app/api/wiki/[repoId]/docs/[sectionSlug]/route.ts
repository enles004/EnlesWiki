import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

type Params = Promise<{ repoId: string; sectionSlug: string }>;

export async function GET(
  request: NextRequest,
  { params }: { params: Params },
) {
  const { repoId, sectionSlug } = await params;
  return proxyToBackend(request, `/api/wiki/${repoId}/docs/${sectionSlug}`, { method: "GET" });
}
