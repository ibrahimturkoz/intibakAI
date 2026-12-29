import { NextRequest, NextResponse } from "next/server";

const API_INTERNAL = process.env.API_INTERNAL_URL ?? "http://127.0.0.1:8000";

async function proxy(request: NextRequest, path: string[]): Promise<NextResponse> {
  const target = `${API_INTERNAL}/${path.join("/")}${request.nextUrl.search}`;
  const headers = new Headers();
  const cookie = request.headers.get("cookie");
  const contentType = request.headers.get("content-type");
  const correlation = request.headers.get("x-correlation-id");
  if (cookie) headers.set("cookie", cookie);
  if (contentType) headers.set("content-type", contentType);
  if (correlation) headers.set("x-correlation-id", correlation);

  const init: RequestInit = {
    method: request.method,
    headers,
    redirect: "manual",
  };
  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = await request.arrayBuffer();
  }

  const upstream = await fetch(target, init);
  const responseHeaders = new Headers();
  const pass = [
    "content-type",
    "content-disposition",
    "x-correlation-id",
    "retry-after",
    "cache-control",
    "etag",
  ];
  for (const key of pass) {
    const value = upstream.headers.get(key);
    if (value) responseHeaders.set(key, value);
  }
  const cookies = upstream.headers.getSetCookie();
  for (const item of cookies) {
    responseHeaders.append("set-cookie", item);
  }
  return new NextResponse(upstream.body, {
    status: upstream.status,
    headers: responseHeaders,
  });
}

type RouteContext = { params: Promise<{ path: string[] }> };

export async function GET(request: NextRequest, context: RouteContext) {
  return proxy(request, (await context.params).path);
}
export async function POST(request: NextRequest, context: RouteContext) {
  return proxy(request, (await context.params).path);
}
export async function PUT(request: NextRequest, context: RouteContext) {
  return proxy(request, (await context.params).path);
}
export async function PATCH(request: NextRequest, context: RouteContext) {
  return proxy(request, (await context.params).path);
}
export async function DELETE(request: NextRequest, context: RouteContext) {
  return proxy(request, (await context.params).path);
}
