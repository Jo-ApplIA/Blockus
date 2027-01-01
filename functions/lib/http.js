const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export class HttpError extends Error {
  constructor(message, status = 400, code = "bad_request") {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export function jsonResponse(data, status = 200, headers = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
      ...headers
    }
  });
}

export async function readJson(request) {
  const length = Number(request.headers.get("content-length") || 0);
  if (length > 16384) {
    throw new HttpError("Requête trop volumineuse.", 413, "payload_too_large");
  }
  let value;
  try {
    value = await request.json();
  } catch {
    throw new HttpError("JSON invalide.", 400, "invalid_json");
  }
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new HttpError("Un objet JSON est attendu.", 400, "invalid_json");
  }
  return value;
}

export function getCookie(request, name) {
  const header = request.headers.get("cookie") || "";
  for (const part of header.split(";")) {
    const index = part.indexOf("=");
    if (index < 0 || part.slice(0, index).trim() !== name) continue;
    try {
      return decodeURIComponent(part.slice(index + 1).trim());
    } catch {
      return null;
    }
  }
  return null;
}

export function setCookie(response, name, value, maxAge) {
  response.headers.append(
    "set-cookie",
    `${name}=${encodeURIComponent(value)}; Path=/; Max-Age=${maxAge}; Secure; HttpOnly; SameSite=Lax`
  );
}

export function badgeSession(request) {
  const existing = getCookie(request, "blockus_badge_session");
  if (existing && UUID_RE.test(existing)) return { id: existing, isNew: false };
  return { id: crypto.randomUUID(), isNew: true };
}

export function handleError(error) {
  if (error instanceof HttpError) {
    return jsonResponse({ error: { code: error.code, message: error.message } }, error.status);
  }
  if (error?.status === 429) {
    return jsonResponse({ error: { code: "rate_limited", message: error.message } }, 429);
  }
  return jsonResponse({ error: { code: "server_error", message: "Erreur serveur." } }, 500);
}
