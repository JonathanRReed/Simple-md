import { validateUserPatch } from "../shared/config.js";
import { configEntries, normalizeConfigValue, validConfigValue } from "../shared/config-schema.js";
import fs from "node:fs";
import path from "node:path";
import { randomUUID } from "node:crypto";
import { DEFAULT_SETTINGS, ZOOM_MAX, ZOOM_MIN, type Settings } from "../shared/types.js";

import { readProfileFile } from "./profile-read.js";

const SETTINGS_FILE_LIMIT = 1_000_000;
const record = (raw: unknown): raw is Record<string, unknown> => raw !== null && typeof raw === "object" && !Array.isArray(raw);

export function sanitizeSettings(raw: unknown): Settings {
  const r = record(raw) ? raw : {};
  const s: Settings = { ...DEFAULT_SETTINGS, recents: [] };
  for (const [, def] of configEntries) {
    const value = normalizeConfigValue(def, r[def.setting]);
    if (validConfigValue(def, value)) Object.assign(s, { [def.setting]: value });
  }
  if (r.width === "narrow" || r.width === "normal" || r.width === "wide") s.width = r.width;
  if (r.typeface === "sans" || r.typeface === "serif") s.typeface = r.typeface;
  if (typeof r.zoom === "number" && Number.isFinite(r.zoom)) s.zoom = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, r.zoom));
  if (Array.isArray(r.recents)) s.recents = r.recents.filter((p): p is string => typeof p === "string").slice(0, 12);
  if (Array.isArray(r.pinnedPaths)) s.pinnedPaths = [...new Set(r.pinnedPaths.filter((p): p is string => typeof p === "string" && path.isAbsolute(p) && !p.includes("\0")))].slice(0, 100);
  if (r.defaultAppOfferDismissed === true) s.defaultAppOfferDismissed = true;
  const b = r.bounds;
  if (record(b) && typeof b.x === "number" && Number.isFinite(b.x) && typeof b.y === "number" && Number.isFinite(b.y) &&
      typeof b.width === "number" && Number.isFinite(b.width) && typeof b.height === "number" && Number.isFinite(b.height) &&
      b.width >= 420 && b.width <= 20_000 && b.height >= 320 && b.height <= 20_000) {
    s.bounds = { x: Math.round(b.x), y: Math.round(b.y), width: Math.round(b.width), height: Math.round(b.height) };
  }
  return s;
}

export function loadLegacySettings(settingsFile: string): unknown {
  try { return JSON.parse(readProfileFile(settingsFile, SETTINGS_FILE_LIMIT).toString("utf8")); }
  catch { return null; }
}

export function loadSettings(settingsFile: string): Settings {
  return sanitizeSettings(loadLegacySettings(settingsFile));
}

export function migrateSettings({ userData, appData, isolated }: { userData: string; appData: string; isolated: boolean }): void {
  if (isolated) return;
  const source = path.join(appData, "Simple-md", "settings.json");
  const target = path.join(userData, "settings.json");
  if (fs.existsSync(target) || !fs.existsSync(source)) return;
  try {
    const raw = readProfileFile(source, SETTINGS_FILE_LIMIT);
    fs.mkdirSync(userData, { recursive: true });
    // Recents live in settings.json. Exclusive creation keeps an existing new profile authoritative.
    fs.writeFileSync(target, raw, { flag: "wx", mode: 0o600 });
  } catch {
    // An unreadable old profile must not prevent startup.
  }
}

let timer: NodeJS.Timeout | undefined;
let pending: { file: string; settings: Settings | Pick<Settings, "recents" | "bounds" | "zoom" | "pinnedPaths"> & Partial<Pick<Settings, "defaultAppOfferDismissed">> } | undefined;

export function flushSettings(): void {
  clearTimeout(timer);
  if (!pending) return;
  const entry = pending;
  pending = undefined;
  const tmp = `${entry.file}.${randomUUID()}.tmp`;
  try {
    fs.mkdirSync(path.dirname(entry.file), { recursive: true });
    fs.writeFileSync(tmp, JSON.stringify(entry.settings, null, 2), { flag: "wx", mode: 0o600 });
    fs.renameSync(tmp, entry.file);
  } catch (err) {
    fs.rmSync(tmp, { force: true });
    console.error("simple-md: could not save settings", err);
  }
}

export function saveSettings(s: Settings, settingsFile: string): void {
  clearTimeout(timer);
  pending = { file: settingsFile, settings: sanitizeSettings(s) };
  timer = setTimeout(flushSettings, 150);
  timer.unref();
}

export function validateEditorSettings(raw: unknown): Partial<Settings> {
  if (!record(raw)) throw new TypeError("Expected settings.");
  const { zenMode, defaultAppOfferDismissed, ...preferences } = raw;
  if (Object.hasOwn(raw, "zenMode") && typeof zenMode !== "boolean") throw new TypeError("Invalid setting: zenMode.");
  const patch: Partial<Settings> = validateUserPatch(preferences);
  if (typeof zenMode === "boolean") patch.zenMode = zenMode;
  if (defaultAppOfferDismissed === true) patch.defaultAppOfferDismissed = true;
  return patch;
}

export function patchSettings(current: Settings, patch: unknown): Settings {
  const next = sanitizeSettings({ ...current, ...(record(patch) ? patch : {}) });
  next.zenMode = record(patch) && typeof patch.zenMode === "boolean" ? patch.zenMode : current.zenMode;
  return next;
}

export function saveState(settings: Settings, settingsFile: string): void {
  clearTimeout(timer);
  pending = { file: settingsFile, settings: { recents: settings.recents, bounds: settings.bounds, zoom: settings.zoom, pinnedPaths: settings.pinnedPaths, ...(settings.defaultAppOfferDismissed ? { defaultAppOfferDismissed: true } : {}) } };
  timer = setTimeout(flushSettings, 150);
  timer.unref();
}
