import { evaluateAndAwardBadges } from "./badges.js";
import { HttpError } from "./http.js";

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const FEATURE_USED = new Set([
  "explanation", "duo", "code_explanation", "code_debug", "code_tests", "web_search", "image", "browser",
  "translation", "summary", "text_analysis", "revision_plan", "course_sheet", "simple_explanation", "math_steps",
  "quiz", "project_ideas", "code_project", "documentation", "code_optimization", "safety"
]);
const AGENTS = new Set([
  "general", "horloge", "chrono", "calcul", "web", "code", "devoirs", "cours", "notes", "emploi_du_temps",
  "navigateur", "anti_triche", "memoire", "traducteur", "resumeur", "verificateur"
]);
const EVENT_FEATURES = {
  "profile.updated": new Set(["display_name", "language", "privacy", "style"]),
  "chat.message": new Set(["chat", "hybrid", "calc"]),
  "section.viewed": new Set(["chat", "info", "team", "profile", "tools"]),
  "feature.used": FEATURE_USED,
  "agent.used": AGENTS,
  "language.alternate": new Set(["en", "es", "de", "it", "pt"])
};
const REQUIRED_FEATURE = new Set(["profile.updated", "section.viewed", "feature.used", "agent.used", "language.alternate"]);
const PUBLIC_EVENT_TYPES = new Set([
  "section.viewed", "feature.used", "agent.used", "tutorial.completed", "language.alternate",
  "reformulation.requested", "share.completed", "feature.suggested", "bug.reported", "survey.completed"
]);
const INTERNAL_EVENT_TYPES = new Set([
  "profile.updated", "chat.message", "feedback.submitted", "feedback.detailed", "memory.saved",
  "synora.linked", "newsletter.subscribed"
]);
const RATE_LIMITS = {
  "chat.message": { count: 20, minutes: 10 },
  "feedback.submitted": { count: 10, minutes: 10 },
  "feedback.detailed": { count: 10, minutes: 10 }
};

function sanitizeEvent(input, allowInternal = false) {
  if (!input || typeof input.type !== "string" || (!PUBLIC_EVENT_TYPES.has(input.type) && !(allowInternal && INTERNAL_EVENT_TYPES.has(input.type)))) {
    throw new HttpError("Événement de badge non pris en charge.", 400, "validation_error");
  }
  const allowedFeatures = EVENT_FEATURES[input.type];
  let feature = null;
  if (input.feature !== undefined && input.feature !== null) {
    if (typeof input.feature !== "string" || !allowedFeatures?.has(input.feature)) {
      throw new HttpError("Fonction ou section non prise en charge.", 400, "validation_error");
    }
    feature = input.feature;
  }
  if (REQUIRED_FEATURE.has(input.type) && !feature) {
    throw new HttpError("La fonction ou la section est obligatoire.", 400, "validation_error");
  }
  if (input.eventId !== undefined && input.eventId !== null && (typeof input.eventId !== "string" || !UUID_RE.test(input.eventId))) {
    throw new HttpError("Identifiant d’événement invalide.", 400, "validation_error");
  }
  return { type: input.type, feature, eventId: input.eventId || null };
}

async function consumeRateLimit(env, userId, bucket, now) {
  const limit = RATE_LIMITS[bucket] || { count: 40, minutes: 10 };
  const windowMs = limit.minutes * 60 * 1000;
  const windowStart = new Date(Math.floor(now.getTime() / windowMs) * windowMs).toISOString();
  const row = await env.DB.prepare(
    "SELECT event_count FROM rate_limits WHERE user_id = ? AND bucket = ? AND window_start = ?"
  ).bind(userId, bucket, windowStart).first();
  if (Number(row?.event_count || 0) >= limit.count) return false;
  await env.DB.prepare(
    `INSERT INTO rate_limits (user_id, bucket, window_start, event_count) VALUES (?, ?, ?, 1)
     ON CONFLICT(user_id, bucket, window_start) DO UPDATE SET event_count = event_count + 1`
  ).bind(userId, bucket, windowStart).run();
  return true;
}

export async function recordUsageEvent(env, userId, input, options = {}) {
  const event = sanitizeEvent(input, options.internal === true);
  const now = options.now || new Date();
  if (options.rateLimit !== false && !await consumeRateLimit(env, userId, event.type, now)) {
    throw new HttpError("Trop d’actions rapidement. Réessaie dans quelques minutes.", 429, "rate_limited");
  }
  const eventId = event.eventId || crypto.randomUUID();
  const sessionId = options.sessionId || crypto.randomUUID();
  const occurredAt = now.toISOString();
  const result = await env.DB.prepare(
    `INSERT OR IGNORE INTO usage_events (user_id, event_id, event_type, feature, session_id, day, occurred_at)
     VALUES (?, ?, ?, ?, ?, ?, ?)`
  ).bind(userId, eventId, event.type, event.feature, sessionId, occurredAt.slice(0, 10), occurredAt).run();
  if (Number(result.meta?.changes ?? 1) === 0) return { duplicate: true, awarded: [] };
  const awarded = await evaluateAndAwardBadges(env, userId, now);
  return { duplicate: false, awarded };
}

export async function recordProfileEvents(env, userId, changes, sessionId) {
  const mapping = { displayName: "display_name", language: "language", privacy: "privacy", style: "style" };
  const awarded = [];
  for (const [key, feature] of Object.entries(mapping)) {
    if (!changes[key]) continue;
    const result = await recordUsageEvent(
      env,
      userId,
      { type: "profile.updated", feature },
      { sessionId, rateLimit: false, internal: true }
    );
    awarded.push(...result.awarded);
  }
  return awarded;
}
