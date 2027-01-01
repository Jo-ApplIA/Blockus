import { deleteSession, SESSION_COOKIE } from "../../lib/auth.js";
import { handleError, jsonResponse, setCookie } from "../../lib/http.js";

export async function onRequestPost(context) {
  try {
    await deleteSession(context.env, context.request);
    const response = jsonResponse({ ok: true });
    setCookie(response, SESSION_COOKIE, "", 0);
    return response;
  } catch (error) {
    return handleError(error);
  }
}
