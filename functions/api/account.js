import { getSessionUser, updateProfile } from "../lib/auth.js";
import { badgeSummary, evaluateAndAwardBadges } from "../lib/badges.js";
import { recordProfileEvents } from "../lib/events.js";
import { badgeSession, handleError, HttpError, jsonResponse, readJson, setCookie } from "../lib/http.js";

export async function onRequestGet(context) {
  try {
    const user = await getSessionUser(context.env, context.request);
    if (!user) throw new HttpError("Connexion requise.", 401, "authentication_required");
    const awarded = await evaluateAndAwardBadges(context.env, user.id);
    return jsonResponse({ user, awarded: awarded.map(badgeSummary) });
  } catch (error) {
    return handleError(error);
  }
}

export async function onRequestPatch(context) {
  const session = badgeSession(context.request);
  try {
    const user = await getSessionUser(context.env, context.request);
    if (!user) throw new HttpError("Connexion requise.", 401, "authentication_required");
    const body = await readJson(context.request);
    const result = await updateProfile(context.env, user.id, body);
    const awarded = await recordProfileEvents(context.env, user.id, result.changes, session.id);
    const response = jsonResponse({ user: result.user, awarded: awarded.map(badgeSummary) });
    if (session.isNew) setCookie(response, "blockus_badge_session", session.id, 1800);
    return response;
  } catch (error) {
    return handleError(error);
  }
}
