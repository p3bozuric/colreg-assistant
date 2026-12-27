import { NextRequest, NextResponse } from "next/server";

/**
 * Guard for the API routes that spend money upstream (LLM, speech-to-text).
 *
 * Two checks, both best-effort:
 * - same origin: a browser on another site cannot use these routes;
 * - rate limit per client address, kept in memory. On serverless hosting each
 *   instance has its own counters, so this slows abuse but does not cap it.
 *   The hard cap is the spending limit set at the LLM provider.
 *
 * Forwarding headers (X-Forwarded-Host, X-Forwarded-For) are believed only on
 * a platform that sets them itself. Anywhere else a caller could write them,
 * so the Host header is used and all callers share one rate limit bucket
 * unless TRUST_PROXY_HEADERS=true says a trusted reverse proxy is in front.
 */

const TRUST_FORWARDED =
  process.env.VERCEL === "1" || process.env.TRUST_PROXY_HEADERS === "true";

const WINDOW_MS = 60_000;
const hits = new Map<string, number[]>();

function clientAddress(request: NextRequest): string {
  if (!TRUST_FORWARDED) return "shared";
  const forwarded = request.headers.get("x-forwarded-for");
  return forwarded?.split(",")[0]?.trim() || "unknown";
}

function isSameOrigin(request: NextRequest): boolean {
  const origin = request.headers.get("origin");
  // Browsers always send Origin on POST. Server-side callers have none.
  if (!origin) return false;
  const host =
    (TRUST_FORWARDED ? request.headers.get("x-forwarded-host") : null) ??
    request.headers.get("host");
  try {
    return new URL(origin).host === host;
  } catch {
    return false;
  }
}

function isRateLimited(key: string, limitPerMinute: number): boolean {
  const now = Date.now();
  const recent = (hits.get(key) ?? []).filter((t) => now - t < WINDOW_MS);
  const limited = recent.length >= limitPerMinute;
  if (!limited) recent.push(now);
  hits.set(key, recent);

  // Keep the map from growing without bound.
  if (hits.size > 5000) {
    for (const [k, times] of hits) {
      if (times.every((t) => now - t >= WINDOW_MS)) hits.delete(k);
    }
  }
  return limited;
}

/** Returns an error response if the request must be refused, otherwise null. */
export function refuse(
  request: NextRequest,
  route: string,
  limitPerMinute: number
): NextResponse | null {
  if (!isSameOrigin(request)) {
    return NextResponse.json({ error: "Forbidden" }, { status: 403 });
  }
  if (isRateLimited(`${route}:${clientAddress(request)}`, limitPerMinute)) {
    return NextResponse.json(
      { error: "Too many requests. Please wait a minute and try again." },
      { status: 429, headers: { "Retry-After": "60" } }
    );
  }
  return null;
}
