import { type NextRequest } from "next/server";

type RouteContext = { params: Promise<{ path: string[] }> };
const requestHeaders = ["content-type", "content-length", "range", "origin"];
const responseHeaders = [
  "content-type", "content-disposition", "content-range", "accept-ranges", "content-length",
  "cache-control", "x-content-type-options", "content-security-policy", "x-accel-buffering",
  "x-next-offset",
];

function selectHeaders(source: Headers, names: string[]) {
  const result = new Headers();
  for (const name of names) {
    const value = source.get(name);
    if (value) result.set(name, value);
  }
  return result;
}

async function forward(request: NextRequest, context: RouteContext): Promise<Response> {
  const { path } = await context.params;
  if (path.some((part) => !/^[a-zA-Z0-9_-]+$/.test(part))) {
    return new Response(null, { status: 404 });
  }
  const origin = request.headers.get("origin");
  const site = request.headers.get("sec-fetch-site");
  const host = request.headers.get("host");
  if (
    !host || !/^(?:127\.0\.0\.1|localhost)(?::\d{1,5})?$/.test(host) ||
    site === "cross-site" || (origin && origin !== `http://${host}`)
  ) {
    return Response.json({ error: { code: "ORIGIN_NOT_ALLOWED" } }, { status: 403 });
  }
  try {
    const api = new URL(process.env.DOCUTRANSLATE_API_URL || "http://127.0.0.1:8000");
    if (api.protocol !== "http:" || !["127.0.0.1", "localhost"].includes(api.hostname)) {
      throw new Error("API must use loopback");
    }
    api.pathname = `/api/v1/${path.join("/")}`;
    api.search = request.nextUrl.search;
    const headers = selectHeaders(request.headers, requestHeaders);
    headers.set("accept-encoding", "identity");
    const init: RequestInit & { duplex?: "half" } = {
      method: request.method, headers, cache: "no-store", redirect: "manual",
      signal: request.signal,
    };
    if (request.body && ["POST", "PUT", "PATCH"].includes(request.method)) {
      init.body = request.body;
      init.duplex = "half";
    }
    const upstream = await fetch(api, init);
    return new Response(upstream.status === 204 ? null : upstream.body, {
      status: upstream.status, headers: selectHeaders(upstream.headers, responseHeaders),
    });
  } catch {
    return Response.json({ error: { code: "STORAGE_UNAVAILABLE" } }, { status: 503 });
  }
}

export const GET = forward;
export const POST = forward;
export const PUT = forward;
export const PATCH = forward;
export const DELETE = forward;
