import { getSessionUser } from "../lib/auth.js";
import { badgeSummary } from "../lib/badges.js";
import { recordUsageEvent } from "../lib/events.js";
import { handleError, HttpError, jsonResponse, readJson } from "../lib/http.js";

const VALUES = new Set(["👍", "👎", "➕", "➖", "✅", "❌"]);
const MODES = new Set(["chat", "hybrid", "calc"]);

export async function onRequestPost(context) {
  try {
    const body = await readJson(context.request);
    if (!VALUES.has(body.value) || !MODES.has(body.mode)) {
      throw new HttpError("Feedback invalide.", 400, "validation_error");
    }
    const user = await getSessionUser(context.env, context.request);
    if (!user) return jsonResponse({ ok: true, awarded: [] });
    const result = await recordUsageEvent(context.env, user.id, {
      type: body.detailed === true ? "feedback.detailed" : "feedback.submitted",
      eventId: typeof body.eventId === "string" ? body.eventId : null
    }, { internal: true });
    return jsonResponse({ ok: true, awarded: result.awarded.map(badgeSummary) });
  } catch (error) {
    return handleError(error);
  }
}
