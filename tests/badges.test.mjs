import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import {
  createSession,
  createUser,
  getSessionUser,
  updateProfile,
  verifyPassword
} from "../functions/lib/auth.js";
import { BADGES, evaluateAndAwardBadges, listBadges } from "../functions/lib/badges.js";
import { recordProfileEvents, recordUsageEvent } from "../functions/lib/events.js";

class D1Adapter {
  constructor(database) {
    this.database = database;
  }

  prepare(sql) {
    const statement = this.database.prepare(sql);
    return {
      bind: (...params) => ({
        all: async () => ({ results: statement.all(...params) }),
        first: async () => statement.get(...params) || null,
        run: async () => {
          const result = statement.run(...params);
          return { success: true, meta: { changes: Number(result.changes) } };
        }
      })
    };
  }
}

function setup() {
  const database = new DatabaseSync(":memory:");
  const migration = readFileSync(new URL("../migrations/0001_blockus_accounts_badges.sql", import.meta.url), "utf8");
  database.exec(migration);
  return { env: { DB: new D1Adapter(database) }, database };
}

async function insertEvent(env, userId, event, index) {
  const occurredAt = event.occurredAt || new Date().toISOString();
  await env.DB.prepare(
    `INSERT INTO usage_events (user_id, event_id, event_type, feature, session_id, day, occurred_at)
     VALUES (?, ?, ?, ?, ?, ?, ?)`
  ).bind(
    userId,
    event.eventId || `event-${index}`,
    event.eventType,
    event.feature || null,
    event.sessionId || "session-test",
    event.day || occurredAt.slice(0, 10),
    occurredAt
  ).run();
}

test("le catalogue contient 50 badges uniques", () => {
  assert.equal(BADGES.length, 50);
  assert.equal(new Set(BADGES.map((badge) => badge.id)).size, 50);
  assert.deepEqual(BADGES.map((badge) => badge.position), Array.from({ length: 50 }, (_, index) => index + 1));
});

test("la création de compte attribue le premier badge et crée une session valide", async () => {
  const { env } = setup();
  const user = await createUser(env, "Test@Example.com", "password1234");
  const awarded = await evaluateAndAwardBadges(env, user.id, new Date("2026-01-01T12:00:00.000Z"));
  assert.equal(user.email, "test@example.com");
  assert.ok(awarded.some((badge) => badge.id === "first_account"));
  assert.equal(await verifyPassword("password1234", user.password_hash), true);
  assert.equal(await verifyPassword("mauvais-mot-de-passe", user.password_hash), false);
  const session = await createSession(env, user.id);
  const request = new Request("https://blockus.test/api/account", {
    headers: { cookie: `blockus_session=${session.token}` }
  });
  const sessionUser = await getSessionUser(env, request);
  assert.equal(sessionUser.id, user.id);
  assert.equal(sessionUser.email, user.email);
});

test("les préférences déclenchent les badges de profil sans stocker de message", async () => {
  const { env } = setup();
  const user = await createUser(env, "profile@example.com", "password1234");
  const result = await updateProfile(env, user.id, {
    displayName: "Jo",
    language: "en",
    memoryEnabled: true,
    styleEnabled: true
  });
  const awarded = await recordProfileEvents(env, user.id, result.changes, crypto.randomUUID());
  const ids = new Set(awarded.map((badge) => badge.id));
  assert.ok(ids.has("display_name"));
  assert.ok(ids.has("language"));
  assert.ok(ids.has("privacy_preferences"));
  assert.ok(ids.has("style"));
  const events = await env.DB.prepare("SELECT event_type, feature FROM usage_events WHERE user_id = ?").bind(user.id).all();
  assert.ok(events.results.every((event) => !("message" in event) && !("content" in event)));
});

test("les événements sont validés et idempotents", async () => {
  const { env } = setup();
  const user = await createUser(env, "events@example.com", "password1234");
  const eventId = crypto.randomUUID();
  const first = await recordUsageEvent(env, user.id, { type: "feature.used", feature: "code_debug", eventId });
  const second = await recordUsageEvent(env, user.id, { type: "feature.used", feature: "code_debug", eventId });
  assert.equal(first.duplicate, false);
  assert.equal(second.duplicate, true);
  assert.ok(first.awarded.some((badge) => badge.id === "code_debug"));
  await assert.rejects(
    recordUsageEvent(env, user.id, { type: "feature.used", feature: "inconnu" }),
    (error) => error.status === 400
  );
  await assert.rejects(
    recordUsageEvent(env, user.id, { type: "chat.message" }),
    (error) => error.status === 400
  );
  await assert.rejects(
    recordUsageEvent(env, user.id, { type: "memory.saved" }),
    (error) => error.status === 400
  );
});

test("le rate limiting côté serveur bloque les actions excessives", async () => {
  const { env } = setup();
  const user = await createUser(env, "limit@example.com", "password1234");
  const now = new Date();
  const windowMs = 10 * 60 * 1000;
  const windowStart = new Date(Math.floor(now.getTime() / windowMs) * windowMs).toISOString();
  await env.DB.prepare(
    "INSERT INTO rate_limits (user_id, bucket, window_start, event_count) VALUES (?, ?, ?, 20)"
  ).bind(user.id, "chat.message", windowStart).run();
  await assert.rejects(
    recordUsageEvent(env, user.id, { type: "chat.message" }, { now, internal: true }),
    (error) => error.status === 429
  );
});

test("l’interface et le binding D1 sont présents", () => {
  const account = readFileSync(new URL("../web/account.html", import.meta.url), "utf8");
  const chat = readFileSync(new URL("../web/chat.html", import.meta.url), "utf8");
  const wrangler = readFileSync(new URL("../wrangler.toml", import.meta.url), "utf8");
  assert.match(account, /id="badge-grid"/);
  assert.match(account, /id="register-form"/);
  assert.match(chat, /id="guided-actions"/);
  assert.ok(!chat.includes("blockus_demo_account"));
  assert.match(wrangler, /binding = "DB"/);
  assert.match(wrangler, /database_id = "[0-9a-f-]{36}"/);
});

test("les 50 règles et les paliers peuvent être débloqués", async () => {
  const { env } = setup();
  const user = await createUser(env, "all@example.com", "password1234");
  const now = new Date("2026-01-07T12:00:00.000Z");
  let index = 0;
  for (const badge of BADGES) {
    const rule = badge.rule;
    if (rule.type === "badges" || rule.event === "account.created" || rule.event === "chat.message") continue;
    if (rule.type === "distinct") {
      const features = rule.event === "section.viewed" ? ["chat", "info", "team"] : ["code", "web"];
      for (const feature of features) {
        await insertEvent(env, user.id, { eventType: rule.event, feature, occurredAt: now.toISOString() }, index++);
      }
      continue;
    }
    for (let count = 0; count < rule.count; count += 1) {
      await insertEvent(env, user.id, {
        eventType: rule.event,
        feature: rule.feature || null,
        occurredAt: now.toISOString()
      }, index++);
    }
  }
  for (let count = 0; count < 10; count += 1) {
    const occurredAt = new Date(Date.UTC(2026, 0, 1 + (count % 7), 12));
    await insertEvent(env, user.id, {
      eventType: "chat.message",
      feature: "hybrid",
      sessionId: `session-${count % 3}`,
      occurredAt: occurredAt.toISOString()
    }, index++);
  }
  const awarded = await evaluateAndAwardBadges(env, user.id, now);
  assert.equal(awarded.length, 50);
  const badges = await listBadges(env, user.id);
  assert.equal(badges.filter((badge) => badge.earnedAt).length, 50);
});
