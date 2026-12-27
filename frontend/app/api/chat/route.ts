import { NextRequest, NextResponse } from "next/server";
import { refuse } from "@/lib/server/guard";

// The backend key stays on the server: the browser talks to this route, and
// this route talks to the backend. NEXT_PUBLIC_* names are read only as a
// fallback for deployments configured before this route existed.
const BACKEND_URL =
  process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const BACKEND_API_KEY = process.env.BACKEND_API_KEY || process.env.NEXT_PUBLIC_API_KEY || "";

const MAX_MESSAGE_LENGTH = 2000;
const SESSION_ID = /^[A-Za-z0-9_-]{8,64}$/;

export const maxDuration = 60;

if (!process.env.BACKEND_API_KEY && process.env.NEXT_PUBLIC_API_KEY) {
  console.warn(
    "BACKEND_API_KEY is not set; falling back to NEXT_PUBLIC_API_KEY, which was public in earlier builds. " +
      "Set BACKEND_URL and BACKEND_API_KEY with a new key. The fallback will be removed in the next release."
  );
}

export async function POST(request: NextRequest) {
  const refused = refuse(request, "chat", 20);
  if (refused) return refused;

  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request" }, { status: 400 });
  }

  const { message, session_id, is_mobile } = (body ?? {}) as Record<string, unknown>;
  if (
    typeof message !== "string" ||
    message.trim().length === 0 ||
    message.length > MAX_MESSAGE_LENGTH ||
    (session_id !== undefined && (typeof session_id !== "string" || !SESSION_ID.test(session_id)))
  ) {
    return NextResponse.json({ error: "Invalid request" }, { status: 400 });
  }

  let upstream: Response;
  try {
    upstream = await fetch(`${BACKEND_URL}/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${BACKEND_API_KEY}`,
      },
      body: JSON.stringify({ message, session_id, is_mobile: is_mobile === true }),
      signal: request.signal,
    });
  } catch (error) {
    console.error("Chat backend unreachable:", error);
    return NextResponse.json({ error: "The assistant is unavailable." }, { status: 502 });
  }

  if (!upstream.ok || !upstream.body) {
    console.error("Chat backend error:", upstream.status);
    return NextResponse.json({ error: "The assistant is unavailable." }, { status: 502 });
  }

  // Pass the event stream through untouched.
  return new Response(upstream.body, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache, no-transform",
    },
  });
}
