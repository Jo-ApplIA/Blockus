import { proxyToBlockus } from "../_proxy.js";

export async function onRequestPost(context) {
  return proxyToBlockus(context);
}

export async function onRequestOptions() {
  return new Response(null, {
    status: 204,
    headers: {
      "access-control-allow-origin": "*",
      "access-control-allow-methods": "POST, OPTIONS",
      "access-control-allow-headers": "content-type, x-api-key, authorization"
    }
  });
}
