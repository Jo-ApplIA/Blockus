import { createSession, createUser, SESSION_COOKIE, toPublicUser } from "../../lib/auth.js";
import { evaluateAndAwardBadges, badgeSummary } from "../../lib/badges.js";
import { handleError, jsonResponse, readJson, setCookie } from "../../lib/http.js";

export async function onRequestPost(context) {
  try {
    const body = await readJson(context.request);
    const user = await createUser(context.env, body.email, body.password);
    const session = await createSession(context.env, user.id);
    const awarded = await evaluateAndAwardBadges(context.env, user.id);
    const response = jsonResponse({
      user: toPublicUser(user),
      awarded: awarded.map(badgeSummary)
    }, 201);
    setCookie(response, SESSION_COOKIE, session.token, 30 * 24 * 60 * 60);
    return response;
  } catch (error) {
    return handleError(error);
  }
}
