export async function proxyToBlockus(context) {
  const { request, env } = context;
  const base = String(env.BLOCKUS_BACKEND_URL || "").trim().replace(/\/+$/, "");

  if (!base) {
    return new Response(JSON.stringify({
      type: "error",
      error: {
        type: "configuration_error",
        message: "BLOCKUS_BACKEND_URL n'est pas configuré dans Cloudflare Pages."
      }
    }), {
      status: 503,
      headers: {
        "content-type": "application/json; charset=utf-8",
        "cache-control": "no-store"
      }
    });
  }

  const incoming = new URL(request.url);
  const target = new URL(base + incoming.pathname);
  target.search = incoming.search;

  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.delete("content-length");

  const backendToken = String(env.BLOCKUS_BACKEND_TOKEN || "").trim();
  if (backendToken) {
    headers.delete("authorization");
    headers.set("x-api-key", backendToken);
  }

  try {
    const response = await fetch(target.toString(), {
      method: request.method,
      headers,
      body: request.method === "GET" || request.method === "HEAD" ? undefined : request.body,
      redirect: "manual"
    });

    const outHeaders = new Headers(response.headers);
    outHeaders.delete("content-encoding");
    outHeaders.delete("content-length");
    outHeaders.set("cache-control", "no-store");

    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: outHeaders
    });
  } catch (error) {
    return new Response(JSON.stringify({
      type: "error",
      error: {
        type: "backend_unreachable",
        message: "Le serveur Blockus est inaccessible depuis Cloudflare."
      }
    }), {
      status: 502,
      headers: {
        "content-type": "application/json; charset=utf-8",
        "cache-control": "no-store"
      }
    });
  }
}
