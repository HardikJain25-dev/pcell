import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { createAdminSession, SESSION_SECONDS } from "@/lib/admin-session";

export async function POST(req: NextRequest) {
  const { password } = await req.json();

  if (!process.env.ADMIN_PASSWORD) {
    return NextResponse.json({ error: "Admin authentication is not configured" }, { status: 500 });
  }

  if (password !== process.env.ADMIN_PASSWORD) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const session = await createAdminSession();
  if (!session) {
    return NextResponse.json({ error: "Admin authentication is not configured" }, { status: 500 });
  }

  const response = NextResponse.json({ success: true });

  response.cookies.set("admin_auth", session, {
    httpOnly: true,
    path: "/",
    sameSite: "strict",
    secure: process.env.NODE_ENV === "production",
    maxAge: SESSION_SECONDS,
  });

  return response;
}
