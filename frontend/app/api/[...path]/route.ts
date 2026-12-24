import type { NextRequest } from "next/server";

// The browser always uses this origin. Only these read-only operations can
// reach Django, and no browser cookies or authorization headers are forwarded.
const allowed = /^(?:analysis|models|evaluation|decisions|downloads\/[a-z-]+\.csv)$/;
const maxBody = 36 * 1024 ** 2 + 64 * 1024; // CSV plus multipart overhead

async function proxy(request: NextRequest) {
  const path = request.nextUrl.pathname.slice("/api/".length);
  if (!allowed.test(path)) return new Response(null, { status: 404 });

  const headers = new Headers();
  let body: ArrayBuffer | undefined;
  if (request.method === "POST") {
    if (path !== "analysis") return new Response(null, { status: 405 });
    const length = Number(request.headers.get("content-length"));
    if (!Number.isSafeInteger(length) || length <= 0 || length > maxBody) {
      return Response.json({ detail: "Choose a non-empty CSV of at most 36 MiB." }, { status: 400 });
    }
    headers.set("content-type", request.headers.get("content-type") ?? "");
    body = await request.arrayBuffer();
  }

  const origin = process.env.DEEPGUARD_API_URL ?? "http://127.0.0.1:8008";
  const url = new URL(`/api/${path}/${request.nextUrl.search}`, origin);
  try {
    const upstream = await fetch(url, {
      method: request.method,
      body,
      headers,
      cache: "no-store",
      redirect: "error",
      signal: request.signal,
    });
    const outgoing = new Headers({ "cache-control": "no-store", "x-content-type-options": "nosniff" });
    for (const name of ["content-type", "content-disposition"]) {
      const value = upstream.headers.get(name);
      if (value) outgoing.set(name, value);
    }
    return new Response(upstream.body, { status: upstream.status, headers: outgoing });
  } catch {
    return Response.json(
      { detail: "The scoring service is unavailable. Check that Django is running." },
      { status: 502 },
    );
  }
}

export { proxy as GET, proxy as POST };
