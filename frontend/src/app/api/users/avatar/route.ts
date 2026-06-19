import { NextRequest, NextResponse } from "next/server";

const BACKEND_BASE_URL =
  process.env.BACKEND_API_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export async function POST(request: NextRequest) {
  const cookieHeader = request.headers.get("cookie");
  const tokenMatch = cookieHeader?.match(/(?:^|;\s*)token=([^;]+)/);
  const token = tokenMatch?.[1];

  if (!token) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const formData = await request.formData();
  const file = formData.get("file") as File;
  if (!file) {
    return NextResponse.json({ error: "No file provided" }, { status: 400 });
  }

  const backendFormData = new FormData();
  backendFormData.append("file", file);

  const res = await fetch(`${BACKEND_BASE_URL}/api/users/avatar`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      Cookie: cookieHeader || "",
    },
    body: backendFormData,
    credentials: "include",
  });

  const data = await res.json();
  const response = NextResponse.json(data, { status: res.status });

  const setCookieHeaders = res.headers.getSetCookie();
  setCookieHeaders.forEach((cookie) => {
    response.headers.append("Set-Cookie", cookie);
  });

  return response;
}
