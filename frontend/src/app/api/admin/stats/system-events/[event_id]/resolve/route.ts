import { NextRequest } from "next/server";
import { proxyToBackend } from "@/libs/api/backend-proxy";

export async function POST(
      request: NextRequest,
      context: { params: Promise<{ event_id: string }> }
) {
      const { event_id } = await context.params;
      return proxyToBackend(request, `/api/admin/stats/system-events/${event_id}/resolve`, {
            method: "POST",
      });
}
