import { configDefaults, configEntries, configSchema, isConfigKey, normalizeConfigValue, validConfigValue, type ConfigDefinition, type ConfigKey, type UserSettings } from "./config-schema.js";
export interface ConfigIssue { line: number; key: string; message: string }
export interface ConfigDocument { source: string; settings: UserSettings; issues: ConfigIssue[] }
function valueAndComment(raw: string): { value: string; comment: string } {
  let quoted = false;
  let escaped = false;
  for (let i = 0; i < raw.length; i++) {
    const char = raw[i];
    if (escaped) { escaped = false; continue; }
    if (quoted && char === "\\") { escaped = true; continue; }
    if (char === '"') quoted = !quoted;
    if (char === "#" && !quoted) {
      const before = raw.slice(0, i);
      return { value: before.trim(), comment: before.slice(before.trimEnd().length) + raw.slice(i) };
    }
  }
  return { value: raw.trim(), comment: raw.slice(raw.trimEnd().length) };
}
function decode(value: string): unknown {
  if (value.startsWith('"')) return JSON.parse(value);
  if (value === "true") return true;
  if (value === "false") return false;
  if (/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(value)) return Number(value);
  return value;
}
// People type yes, On or Dark in a config file, and mean it.
function forgive(def: ConfigDefinition, value: unknown): unknown {
  if (typeof value !== "string") return value;
  const typed = value.toLowerCase();
  if (def.kind === "boolean") return ["true", "yes", "on"].includes(typed) ? true : ["false", "no", "off"].includes(typed) ? false : value;
  if (def.kind === "choice") return def.options.find(option => option.toLowerCase() === typed) ?? value;
  return value;
}
function expected(key: ConfigKey): string {
  const def = configSchema[key];
  switch (def.kind) {
    case "boolean": return `${key} must be true or false.`;
    case "number": return `${key} must be a ${def.setting === "outlineRailLevels" ? "whole " : ""}number from ${def.min} to ${def.max}.`;
    case "choice": return `${key} must be ${def.options.slice(0, -1).join(", ")} or ${def.options.at(-1)}.`;
    case "font": return `${key} must be a font name.`;
    case "text": return `${key} must be a folder inside the file’s folder.`;
  }
}
const otherNames = new Map<string, ConfigKey>([["theme", "appearance"], ["live-preview", "mode"]]);
function editDistance(a: string, b: string): number {
  let row = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const next = [i];
    for (let j = 1; j <= b.length; j++) next[j] = Math.min(row[j]! + 1, next[j - 1]! + 1, row[j - 1]! + Number(a[i - 1] !== b[j - 1]));
    row = next;
  }
  return row[b.length]!;
}
function nearestKey(key: string): ConfigKey | undefined {
  const typed = key.toLowerCase().replaceAll("_", "-");
  if (isConfigKey(typed)) return typed;
  if (otherNames.has(typed)) return otherNames.get(typed);
  if (typed.length < 4) return undefined;
  return (configEntries.find(([name]) => name.endsWith(`-${typed}`)) ?? configEntries.find(([name]) => editDistance(name, typed) <= 2))?.[0];
}
/** One line about the first bad line, or nothing. */
export function configProblem(issues: readonly ConfigIssue[]): string {
  const first = issues[0];
  if (!first) return "";
  const count = issues.length === 1 ? "1 problem" : `${issues.length} problems`;
  return `${count} in the config. ${first.line ? `Line ${first.line}: ` : ""}${first.message}`;
}
export function parseConfig(source: string): ConfigDocument {
  const settings = { ...configDefaults };
  const issues: ConfigIssue[] = [];
  source.split(/\r?\n/).forEach((line, index) => {
    if (/^\s*(?:#.*)?$/.test(line)) return;
    const match = line.match(/^\s*([\w-]+)\s*=\s*(.*)$/);
    const key = match?.[1] ?? "";
    const issue = (message: string) => issues.push({ line: index + 1, key, message });
    if (!match) { issue("Expected key = value."); return; }
    if (key === "zen-mode") return; // Retired session toggle. Old config files remain valid.
    if (!isConfigKey(key)) {
      const near = nearestKey(key);
      issue(near ? `Unknown key: ${key}. Did you mean ${near}?` : `Unknown key: ${key}.`);
      return;
    }
    const def = configSchema[key];
    try {
      const value = normalizeConfigValue(def, forgive(def, decode(valueAndComment(match[2]!).value)));
      if (!validConfigValue(def, value)) { issue(expected(key)); return; }
      Object.assign(settings, { [def.setting]: value });
    } catch { issue(expected(key)); }
  });
  return { source, settings, issues };
}
export function encodeConfigValue(value: UserSettings[keyof UserSettings]): string {
  return typeof value === "string" && !/^[\w.-]+$/.test(value) ? JSON.stringify(value) : String(value);
}
// Only patched keys change. Other bytes, including unknown and invalid lines, survive.
export function serializeConfig(source: string, patch: Partial<UserSettings>, replacing?: Partial<UserSettings>): string {
  const changed = new Map<ConfigKey, UserSettings[keyof UserSettings]>();
  for (const [key, def] of configEntries) {
    if (replacing && !Object.hasOwn(replacing, def.setting)) continue;
    const value = normalizeConfigValue(def, patch[def.setting]);
    if (value === undefined) continue;
    if (!validConfigValue(def, value)) throw new TypeError(`Invalid value for ${key}.`);
    changed.set(key, value);
  }
  const eol = source.includes("\r\n") ? "\r\n" : "\n";
  const seen = new Set<ConfigKey>();
  let result = source.replace(/[^\r\n]+/g, line => {
    const match = line.match(/^(\s*)([\w-]+)(\s*=\s*)(.*)$/);
    if (!match || !isConfigKey(match[2]!)) return line;
    const key = match[2];
    if (!changed.has(key)) return line;
    const { value, comment } = valueAndComment(match[4]!);
    // A migration only replaces matching values in an already validated config.
    if (replacing && decode(value) !== replacing[configSchema[key].setting]) return line;
    seen.add(key);
    return `${match[1]}${key}${match[3]}${encodeConfigValue(changed.get(key)!)}${comment}`;
  });
  if (replacing) return result;
  for (const [key, value] of changed) {
    if (seen.has(key)) continue;
    if (result && !result.endsWith("\n")) result += eol;
    result += `${key} = ${encodeConfigValue(value)}${eol}`;
  }
  return result;
}
export function validateUserPatch(raw: unknown): Partial<UserSettings> {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) throw new TypeError("Expected settings.");
  const patch: Partial<UserSettings> = {};
  for (const [setting, value] of Object.entries(raw)) {
    const entry = configEntries.find(([, def]) => def.setting === setting);
    if (!entry) throw new TypeError(`Invalid setting: ${setting}.`);
    const normalized = normalizeConfigValue(entry[1], value);
    if (!validConfigValue(entry[1], normalized)) throw new TypeError(`Invalid setting: ${setting}.`);
    Object.assign(patch, { [setting]: normalized });
  }
  return patch;
}
