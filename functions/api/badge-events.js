import { getSessionUser } from "../lib/auth.js";
import { badgeSummary } from "../lib/badges.js";
import { recordUsageEvent } from "../lib/events.js";
import { badgeSession, handleError, HttpError, jsonResponse, readJson, setCookie } from "../lib/http.js";

export async function onRequestPost(context) {
  const session = badgeSession(context.request);
  try {
    const user = await getSessionUser(context.env, context.request);
    if (!user) throw new HttpError("Connexion requise pour gagner un badge.", 401, "authentication_required");
    const body = await readJson(context.request);
    const result = await recordUsageEvent(context.env, user.id, body, { sessionId: session.id });
    const response = jsonResponse({ ok: true, duplicate: result.duplicate, awarded: result.awarded.map(badgeSummary) });
    if (session.isNew) setCookie(response, "blockus_badge_session", session.id, 1800);
    return response;
  } catch (error) {
    return handleError(error);
  }
}
