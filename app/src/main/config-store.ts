import fs from "node:fs";
import path from "node:path";
import { randomUUID } from "node:crypto";
import { parseConfig, serializeConfig, type ConfigDocument, type ConfigIssue } from "../shared/config.js";
import { configEntries, type UserSettings } from "../shared/config-schema.js";
import type { Settings } from "../shared/types.js";
export function configPath(options: { platform: NodeJS.Platform; home: string; appData: string; env: NodeJS.ProcessEnv }): string {
  if (options.env.SMD_USER_DATA) return path.join(options.env.SMD_USER_DATA, "config");
  if (options.platform === "win32") return path.join(options.appData, "SimpleMD", "config");
  return path.join(options.env.XDG_CONFIG_HOME || path.join(options.home, ".config"), "simplemd", "config");
}
export function migrateUserSettings(raw: unknown, legacy: Settings): UserSettings {
  const result = Object.fromEntries(configEntries.map(([, def]) => [def.setting, legacy[def.setting]])) as UserSettings;
  if (raw && typeof raw === "object") {
    if ("typeface" in raw) result.readingFontFamily = legacy.typeface === "sans" ? "system-ui" : "Charter";
    if ("width" in raw) result.contentWidth = { narrow: 54, normal: 66, wide: 100 }[legacy.width];
  }
  return result;
}
function readConfigSource(file: string): string {
  const fd = fs.openSync(file, fs.constants.O_RDONLY | fs.constants.O_NONBLOCK);
  try {
    const stat = fs.fstatSync(fd);
    if (!stat.isFile()) throw new Error("Config must be a regular file.");
    if (stat.size >= 1_000_000) throw new Error("Config must be under 1 MB.");
    const bytes = Buffer.alloc(1_000_000);
    let length = 0;
    while (length < bytes.length) {
      const count = fs.readSync(fd, bytes, length, bytes.length - length, null);
      if (!count) return bytes.subarray(0, length).toString("utf8");
      length += count;
    }
    throw new Error("Config must be under 1 MB.");
  } finally { fs.closeSync(fd); }
}
/**
 * Names one version of the config file from `stat` alone, or says that there is none. A volume
 * whose timestamps stop at whole milliseconds cannot tell two quick writes of one size apart.
 */
function configVersion(file: string): string {
  try {
    const stat = fs.statSync(file, { throwIfNoEntry: false });
    if (!stat) return "missing";
    return stat.mtimeMs % 1 === 0 && stat.ctimeMs % 1 === 0 ? "coarse" : `${stat.dev}:${stat.ino}:${stat.size}:${stat.mtimeMs}:${stat.ctimeMs}`;
  } catch { return "missing"; }
}
/** Retry interval while the config is missing or a required watcher is unavailable. */
const WATCH_RETRY_MS = 2000;

export class ConfigStore {
  document: ConfigDocument;
  private stopWatching?: () => void;
  private timer?: NodeJS.Timeout;
  private version = "missing";
  constructor(readonly file: string, initial: UserSettings, private report: (issues: ConfigIssue[]) => void = issues => {
    for (const issue of issues) console.error(`simplemd config:${issue.line}: ${issue.message}`);
  }) {
    fs.mkdirSync(path.dirname(file), { recursive: true });
    if (!fs.existsSync(file)) {
      try { fs.writeFileSync(file, serializeConfig("# SimpleMD\n", initial), { flag: "wx", mode: 0o600 }); }
      catch (error) { if (!(error && typeof error === "object" && "code" in error && error.code === "EEXIST")) throw error; }
    }
    this.document = this.read();
    this.report(this.document.issues);
  }
  private read(): ConfigDocument {
    // Taken before the read: a write that lands in between changes the version and is read again.
    this.version = configVersion(this.file);
    try { return parseConfig(readConfigSource(this.file)); }
    catch (error) { return { ...parseConfig(""), issues: [{ line: 0, key: "", message: `Cannot read config: ${error instanceof Error ? error.message : String(error)}` }] }; }
  }
  set(patch: Partial<UserSettings>): UserSettings {
    const source = fs.existsSync(this.file) ? readConfigSource(this.file) : "";
    const next = serializeConfig(source, patch);
    if (next !== source) {
      const target = fs.existsSync(this.file) ? fs.realpathSync(this.file) : this.file;
      const temporary = `${target}.${randomUUID()}.tmp`;
      try {
        const mode = fs.existsSync(this.file) ? fs.statSync(this.file).mode & 0o777 : 0o600;
        fs.writeFileSync(temporary, next, { flag: "wx", mode, flush: true });
        fs.renameSync(temporary, target);
        if (process.platform !== "win32") {
          try {
            const fd = fs.openSync(path.dirname(target), "r");
            try { fs.fsyncSync(fd); } finally { fs.closeSync(fd); }
          } catch (error) { console.error("simplemd: could not sync the config directory", error); }
        }
      } finally { fs.rmSync(temporary, { force: true }); }
    }
    this.document = this.read();
    this.report(this.document.issues);
    return this.document.settings;
  }
  /**
   * Follows the config through its folder, so an edit, an atomic replacement, a deletion and a
   * re-creation each arrive as an event. If the file or a required watch is unavailable,
   * retry the watch and check for edits every `retryMs`.
   */
  watch(onChange: (settings: UserSettings) => void, retryMs = WATCH_RETRY_MS): void {
    let watchers: fs.FSWatcher[] = [];
    let armed = "";
    let retry: NodeJS.Timeout | undefined;
    const changed = () => {
      clearTimeout(this.timer);
      this.timer = setTimeout(() => { this.timer = undefined; reload(); }, 70);
      this.timer.unref();
    };
    // The config can be a symlink. Both its own folder and its target's folder are watched.
    const arm = () => {
      const targets = new Set([path.resolve(this.file)]);
      try { targets.add(fs.realpathSync.native(this.file)); } catch { /* A missing file is still followed through its folder. */ }
      const folders = [...targets].map(target => {
        const folder = path.dirname(target), name = path.basename(target);
        try {
          const stat = fs.statSync(folder, { throwIfNoEntry: false });
          return { folder, name, id: stat ? `${stat.dev}:${stat.ino}` : "" };
        } catch { return { folder, name, id: "" }; }
      });
      const wanted = JSON.stringify(folders);
      if (wanted === armed) return;
      for (const watcher of watchers) watcher.close();
      watchers = [];
      armed = wanted;
      for (const { folder, name, id } of folders) {
        if (!id) { armed = ""; continue; }
        try {
          // Some systems report the folder itself being moved or removed under the folder's own name.
          const own = path.basename(folder);
          const watcher = fs.watch(folder, { persistent: false }, (_event, changedName) => { if (changedName === null || String(changedName) === name || String(changedName) === own) changed(); });
          // A folder that was removed can end its watcher. The retry below finds the folder again.
          watcher.on("error", () => { armed = ""; changed(); });
          watchers.push(watcher);
        } catch { armed = ""; }
      }
    };
    const updateRetry = () => {
      if (!armed || this.version === "missing") retry ??= setInterval(() => {
        arm();
        const current = configVersion(this.file);
        if (current !== this.version || current === "coarse") {
          if (this.timer === undefined) changed();
        } else updateRetry();
      }, retryMs).unref();
      else { clearInterval(retry); retry = undefined; }
    };
    const reload = () => {
      arm();
      const next = this.read();
      updateRetry();
      if (next.source === this.document.source && JSON.stringify(next.issues) === JSON.stringify(this.document.issues)) return;
      this.document = next;
      this.report(next.issues);
      onChange(next.settings);
    };
    arm();
    updateRetry();
    // An edit made between the first read and the moment the system starts reporting raised no
    // event. A stat now and one more shortly after find it, without reading the file a second time.
    const settle = () => {
      const current = configVersion(this.file);
      if (current !== this.version || current === "missing" || current === "coarse") changed();
    };
    const settled = setTimeout(settle, 250);
    settled.unref();
    this.stopWatching = () => { clearTimeout(settled); clearInterval(retry); for (const watcher of watchers) watcher.close(); watchers = []; };
    settle();
  }

  close(): void { clearTimeout(this.timer); this.stopWatching?.(); }
}
