import { NextRequest, NextResponse } from "next/server";
import { ApiResponse } from "@/types/common.types";

const BACKEND_BASE_URL =
  process.env.BACKEND_API_URL || process.env.NEXT_PUBLIC_API_BASE_URL;

export interface ProxyOptions {
  method?: "GET" | "POST" | "PUT" | "DELETE" | "PATCH";
  body?: unknown;
  headers?: Record<string, string>;
  params?: Record<string, string>;
}

export async function proxyToBackend(
  request: NextRequest,
  backendPath: string,
  options: ProxyOptions = {},
): Promise<NextResponse> {
  try {
    if (!BACKEND_BASE_URL) {
      console.error("BACKEND_BASE_URL is not configured");
      return NextResponse.json(
        {
          message: "Backend URL is not configured",
          data: null,
        } as unknown as ApiResponse<unknown>,
        { status: 500 },
      );
    }

    const method = options.method || request.method;
    const fullUrl = `${BACKEND_BASE_URL}${backendPath}`;
    const url = new URL(fullUrl);

    if (options.params) {
      Object.entries(options.params).forEach(([key, value]) => {
        url.searchParams.append(key, value);
      });
    }

    let body: string | undefined;
    if (options.body) {
      body = JSON.stringify(options.body);
    } else if (method !== "GET" && method !== "HEAD") {
      try {
        body = await request.text();
      } catch { }
    }

    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...options.headers,
    };

    const cookieHeader = request.headers.get("cookie");
    if (cookieHeader) {
      headers["Cookie"] = cookieHeader;
    }

    const response = await fetch(url.toString(), {
      method,
      headers,
      body,
      credentials: "include",
      redirect: "manual",
    });

    if (
      response.status >= 300 &&
      response.status < 400
    ) {
      const location = response.headers.get("location");
      if (location) {
        const redirectRes = NextResponse.redirect(location);
        const setCookieHeaders = response.headers.getSetCookie();
        setCookieHeaders.forEach((cookie) => {
          redirectRes.headers.append("Set-Cookie", cookie);
        });
        return redirectRes;
      }
    }

    let data: unknown;
    if (response.status === 204) {
      data = {};
    } else {
      const contentType = response.headers.get("content-type");
      if (contentType?.includes("application/json")) {
        try {
          data = await response.json();
        } catch (e) {
          console.error("Failed to parse JSON response:", e);
          data = await response.text();
        }
      } else {
        data = await response.text();
      }
    }

    const nextResponse = NextResponse.json(data, {
      status: response.status,
    });

    const setCookieHeaders = response.headers.getSetCookie();
    setCookieHeaders.forEach((cookie) => {
      nextResponse.headers.append("Set-Cookie", cookie);
    });

    return nextResponse;
  } catch (error: unknown) {
    console.error("Backend proxy error:", error as Error);
    return NextResponse.json(
      {
        message: "Internal server error",
        data: null,
      } as unknown as ApiResponse<unknown>,
      { status: 500 },
    );
  }
}

export function getQueryParams(request: NextRequest): Record<string, string> {
  const params: Record<string, string> = {};
  request.nextUrl.searchParams.forEach((value, key) => {
    params[key] = value;
  });
  return params;
}
