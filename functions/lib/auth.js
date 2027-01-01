import { getCookie, HttpError } from "./http.js";

export const SESSION_COOKIE = "blockus_session";
const SESSION_DURATION_MS = 30 * 24 * 60 * 60 * 1000;
const PBKDF2_ITERATIONS = 210000;
const encoder = new TextEncoder();
const USER_COLUMNS = "id, email, display_name, password_hash, language, role, memory_enabled, style_enabled, created_at, updated_at";
const LANGUAGES = new Set(["fr", "en", "es", "de"]);

function toBase64Url(bytes) {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

function fromBase64Url(value) {
  const base64 = value.replace(/-/g, "+").replace(/_/g, "/");
  const binary = atob(base64);
  return Uint8Array.from(binary, (character) => character.charCodeAt(0));
}

function randomToken() {
  return toBase64Url(crypto.getRandomValues(new Uint8Array(32)));
}

async function derivePassword(password, salt) {
  const key = await crypto.subtle.importKey(
    "raw",
    encoder.encode(password),
    "PBKDF2",
    false,
    ["deriveBits"]
  );
  const bits = await crypto.subtle.deriveBits(
    { name: "PBKDF2", salt, iterations: PBKDF2_ITERATIONS, hash: "SHA-256" },
    key,
    256
  );
  return new Uint8Array(bits);
}

function equalBytes(left, right) {
  if (left.length !== right.length) return false;
  let difference = 0;
  for (let index = 0; index < left.length; index += 1) difference |= left[index] ^ right[index];
  return difference === 0;
}

export function normalizeEmail(value) {
  return String(value || "").trim().toLowerCase();
}

export function validateRegistration(email, password) {
  const normalized = normalizeEmail(email);
  if (normalized.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalized)) {
    throw new HttpError("Adresse e-mail invalide.", 400, "validation_error");
  }
  const value = String(password || "");
  if (value.length < 12 || value.length > 128) {
    throw new HttpError("Le mot de passe doit contenir entre 12 et 128 caractères.", 400, "validation_error");
  }
  return { email: normalized, password: value };
}

export async function hashPassword(password) {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const hash = await derivePassword(password, salt);
  return `pbkdf2_sha256$${PBKDF2_ITERATIONS}$${toBase64Url(salt)}$${toBase64Url(hash)}`;
}

export async function verifyPassword(password, stored) {
  const parts = String(stored || "").split("$");
  if (parts.length !== 4 || parts[0] !== "pbkdf2_sha256") return false;
  const iterations = Number(parts[1]);
  if (iterations !== PBKDF2_ITERATIONS) return false;
  try {
    const expected = fromBase64Url(parts[3]);
    const actual = await derivePassword(String(password || ""), fromBase64Url(parts[2]));
    return equalBytes(actual, expected);
  } catch {
    return false;
  }
}

export async function hashToken(token) {
  const digest = await crypto.subtle.digest("SHA-256", encoder.encode(token));
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}

export function toPublicUser(user) {
  if (!user) return null;
  return {
    id: user.id,
    email: user.email,
    displayName: user.display_name,
    language: user.language,
    role: user.role,
    memoryEnabled: Boolean(user.memory_enabled),
    styleEnabled: Boolean(user.style_enabled),
    createdAt: user.created_at
  };
}

export async function findUserByEmail(env, email) {
  return env.DB.prepare(`SELECT ${USER_COLUMNS} FROM users WHERE email = ?`).bind(normalizeEmail(email)).first();
}

export async function getUserById(env, id) {
  return env.DB.prepare(`SELECT ${USER_COLUMNS} FROM users WHERE id = ?`).bind(id).first();
}

export async function createUser(env, email, password) {
  const credentials = validateRegistration(email, password);
  if (await findUserByEmail(env, credentials.email)) {
    throw new HttpError("Un compte utilise déjà cette adresse.", 409, "email_taken");
  }
  const now = new Date().toISOString();
  const user = {
    id: crypto.randomUUID(),
    email: credentials.email,
    passwordHash: await hashPassword(credentials.password),
    createdAt: now
  };
  try {
    await env.DB.prepare(
      `INSERT INTO users (id, email, display_name, password_hash, language, role, memory_enabled, style_enabled, created_at, updated_at)
       VALUES (?, ?, NULL, ?, 'fr', 'user', 0, 0, ?, ?)`
    ).bind(user.id, user.email, user.passwordHash, user.createdAt, user.createdAt).run();
  } catch (error) {
    if (String(error.message || "").includes("UNIQUE")) {
      throw new HttpError("Un compte utilise déjà cette adresse.", 409, "email_taken");
    }
    throw error;
  }
  return getUserById(env, user.id);
}

export async function createSession(env, userId) {
  const token = randomToken();
  const now = new Date();
  const expiresAt = new Date(now.getTime() + SESSION_DURATION_MS).toISOString();
  await env.DB.prepare(
    "INSERT INTO sessions (token_hash, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)"
  ).bind(await hashToken(token), userId, expiresAt, now.toISOString()).run();
  return { token, expiresAt };
}

export async function getSessionUser(env, request) {
  const token = getCookie(request, SESSION_COOKIE);
  if (!token) return null;
  const tokenHash = await hashToken(token);
  const user = await env.DB.prepare(
    `SELECT u.id, u.email, u.display_name, u.password_hash, u.language, u.role,
            u.memory_enabled, u.style_enabled, u.created_at, u.updated_at
     FROM sessions s JOIN users u ON u.id = s.user_id
     WHERE s.token_hash = ? AND s.expires_at > ?`
  ).bind(tokenHash, new Date().toISOString()).first();
  if (!user) return null;
  return toPublicUser(user);
}

export async function deleteSession(env, request) {
  const token = getCookie(request, SESSION_COOKIE);
  if (!token) return;
  await env.DB.prepare("DELETE FROM sessions WHERE token_hash = ?").bind(await hashToken(token)).run();
}

function validateDisplayName(value) {
  const name = String(value || "").trim();
  if (name.length > 40 || /[\u0000-\u001f\u007f]/.test(name)) {
    throw new HttpError("Pseudo invalide : 40 caractères maximum.", 400, "validation_error");
  }
  return name || null;
}

export async function updateProfile(env, userId, input) {
  const current = await getUserById(env, userId);
  if (!current) throw new HttpError("Compte introuvable.", 404, "not_found");
  const sets = [];
  const values = [];
  const changes = {};
  if (Object.hasOwn(input, "displayName")) {
    const displayName = validateDisplayName(input.displayName);
    sets.push("display_name = ?");
    values.push(displayName);
    changes.displayName = Boolean(displayName);
  }
  if (Object.hasOwn(input, "language")) {
    const language = String(input.language || "");
    if (!LANGUAGES.has(language)) throw new HttpError("Langue non prise en charge.", 400, "validation_error");
    sets.push("language = ?");
    values.push(language);
    changes.language = true;
  }
  if (Object.hasOwn(input, "memoryEnabled")) {
    if (typeof input.memoryEnabled !== "boolean") throw new HttpError("Préférence mémoire invalide.", 400, "validation_error");
    sets.push("memory_enabled = ?");
    values.push(input.memoryEnabled ? 1 : 0);
    changes.privacy = true;
  }
  if (Object.hasOwn(input, "styleEnabled")) {
    if (typeof input.styleEnabled !== "boolean") throw new HttpError("Préférence style invalide.", 400, "validation_error");
    sets.push("style_enabled = ?");
    values.push(input.styleEnabled ? 1 : 0);
    changes.style = true;
  }
  if (!sets.length) throw new HttpError("Aucune préférence à modifier.", 400, "validation_error");
  sets.push("updated_at = ?");
  values.push(new Date().toISOString(), userId);
  await env.DB.prepare(`UPDATE users SET ${sets.join(", ")} WHERE id = ?`).bind(...values).run();
  return { user: toPublicUser(await getUserById(env, userId)), changes };
}
