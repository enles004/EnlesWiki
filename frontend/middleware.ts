import { NextRequest, NextResponse } from "next/server";
import { DEFAULT_PAGE_PATH } from "@/config/menu-config";

const ADMIN_HOME = "/admin/dashboard";

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  const isLogged      = request.cookies.get("is_logged")?.value === "1";
  const userRoleCookie = request.cookies.get("user_role")?.value;
  // Only enforce role-based routing when the cookie is explicitly set.
  // Sessions from before this change won't have it; fall back to client-side guards.
  const roleKnown     = userRoleCookie !== undefined;
  const isAdminRole   = userRoleCookie === "admin";
  const isAdminPath   = pathname.startsWith("/admin");

  const authPages = [
    "/login",
    "/refresh-token",
    "/forgot-password",
    "/reset-password",
  ];
  const publicPaths = [...authPages, "/", "/error", "/maintenance"];
  const isPublicPath =
    pathname === "/" || publicPaths.some((path) => pathname.startsWith(path));

  // Public / auth pages
  if (isPublicPath) {
    const isAuthPage = authPages.some((path) => pathname.startsWith(path));
    if (isAuthPage && isLogged && pathname !== "/error") {
      // Redirect to role-appropriate home on auth pages (e.g. /login when already logged in)
      const dest = roleKnown && isAdminRole ? ADMIN_HOME : DEFAULT_PAGE_PATH;
      return NextResponse.redirect(new URL(dest, request.url));
    }
    return NextResponse.next();
  }

  // Not logged in → redirect to login
  if (!isLogged) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("redirect", pathname);
    return NextResponse.redirect(loginUrl);
  }

  // Role-based routing — only when cookie is present (new sessions)
  if (roleKnown) {
    // Admin user trying to access regular user routes → send to admin home
    if (isAdminRole && !isAdminPath) {
      return NextResponse.redirect(new URL(ADMIN_HOME, request.url));
    }
    // Regular user trying to access admin routes → send to user home
    if (!isAdminRole && isAdminPath) {
      return NextResponse.redirect(new URL(DEFAULT_PAGE_PATH, request.url));
    }
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico).*)"],
};
