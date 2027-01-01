import { getSessionUser } from "../lib/auth.js";
import { listBadges } from "../lib/badges.js";
import { handleError, HttpError, jsonResponse } from "../lib/http.js";

export async function onRequestGet(context) {
  try {
    const user = await getSessionUser(context.env, context.request);
    if (!user) throw new HttpError("Connexion requise.", 401, "authentication_required");
    const badges = await listBadges(context.env, user.id);
    return jsonResponse({ badges, total: badges.length, earned: badges.filter((badge) => badge.earnedAt).length });
  } catch (error) {
    return handleError(error);
  }
}
