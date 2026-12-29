import { NextRequest, NextResponse } from "next/server";

const AUTH_COOKIE_NAME = "campus_qa_session";
const PUBLIC_PATHS = new Set(["/register", "/login"]);

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  if (PUBLIC_PATHS.has(pathname)) {
    return NextResponse.next();
  }

  const hasSessionCookie = Boolean(request.cookies.get(AUTH_COOKIE_NAME)?.value);
  if (!hasSessionCookie) {
    const url = request.nextUrl.clone();
    url.pathname = "/register";
    url.search = "";
    return NextResponse.redirect(url);
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/((?!api/|media/|_next/|manifest\\.webmanifest|sw\\.js|icon\\.svg|robots\\.txt|favicon\\.ico).*)",
  ],
};
