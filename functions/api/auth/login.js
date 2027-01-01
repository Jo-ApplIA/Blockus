import {
  createSession,
  findUserByEmail,
  SESSION_COOKIE,
  toPublicUser,
  verifyPassword
} from "../../lib/auth.js";
import { badgeSummary, evaluateAndAwardBadges } from "../../lib/badges.js";
import { handleError, HttpError, jsonResponse, readJson, setCookie } from "../../lib/http.js";

export async function onRequestPost(context) {
  try {
    const body = await readJson(context.request);
    const user = await findUserByEmail(context.env, body.email);
    if (!user || !await verifyPassword(String(body.password || ""), user.password_hash)) {
      throw new HttpError("E-mail ou mot de passe incorrect.", 401, "invalid_credentials");
    }
    const session = await createSession(context.env, user.id);
    const awarded = await evaluateAndAwardBadges(context.env, user.id);
    const response = jsonResponse({ user: toPublicUser(user), awarded: awarded.map(badgeSummary) });
    setCookie(response, SESSION_COOKIE, session.token, 30 * 24 * 60 * 60);
    return response;
  } catch (error) {
    return handleError(error);
  }
}
