import { proxyToBlockus } from "../_proxy.js";
import { getSessionUser } from "../lib/auth.js";
import { recordUsageEvent } from "../lib/events.js";
import { badgeSession, setCookie } from "../lib/http.js";

const MODES = new Set(["chat", "hybrid", "calc"]);

async function readBadgeMetadata(request) {
  try {
    const body = await request.clone().json();
    const metadata = body.metadata && typeof body.metadata === "object" ? body.metadata : {};
    return {
      mode: MODES.has(metadata.ui_mode) ? metadata.ui_mode : null,
      events: Array.isArray(metadata.badge_events) ? metadata.badge_events.slice(0, 5) : []
    };
  } catch {
    return { mode: null, events: [] };
  }
}

export async function onRequestPost(context) {
  const session = badgeSession(context.request);
  let user = null;
  try {
    user = await getSessionUser(context.env, context.request);
  } catch {
    user = null;
  }
  const metadata = await readBadgeMetadata(context.request);
  const response = await proxyToBlockus(context);
  if (response.ok && user) {
    const record = async () => {
      await recordUsageEvent(context.env, user.id, {
        type: "chat.message",
        feature: metadata.mode
      }, { sessionId: session.id, internal: true });
      await Promise.allSettled(metadata.events.map((event) => recordUsageEvent(
        context.env,
        user.id,
        event,
        { sessionId: session.id }
      )));
    };
    if (typeof context.waitUntil === "function") context.waitUntil(record().catch(() => null));
    else await record().catch(() => null);
  }
  if (user && session.isNew) setCookie(response, "blockus_badge_session", session.id, 1800);
  return response;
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
