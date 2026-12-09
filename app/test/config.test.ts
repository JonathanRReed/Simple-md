import { expect, spyOn, test } from "bun:test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { clampSidebarWidth, configDefaults } from "../src/shared/config-schema";
import { configProblem, parseConfig, serializeConfig, validateUserPatch } from "../src/shared/config";
import { ConfigStore, configPath } from "../src/main/config-store";
import { sanitizeSettings } from "../src/main/settings-store";

test("tab settings round trip and sidebar width clamps at every config boundary", () => {
  expect(configDefaults.tabStyle).toBe("top"); expect(configDefaults.sidebarWidth).toBe(180);
  const patch = { tabStyle: "sidebar", sidebarWidth: 301, sidebarCollapsed: true } as const;
  expect(parseConfig(serializeConfig("# Tabs\r\n", patch)).settings).toMatchObject(patch);
  for (const [input, expected] of [[1, 140], [900, 420], [250.7, 251]]) {
    expect(clampSidebarWidth(input!)).toBe(expected!);
    expect(parseConfig(`sidebar-width = ${input}`).settings.sidebarWidth).toBe(expected!);
    expect(parseConfig(serializeConfig("", { sidebarWidth: input! })).settings.sidebarWidth).toBe(expected!);
    expect(validateUserPatch({ sidebarWidth: input! }).sidebarWidth).toBe(expected!);
    expect(sanitizeSettings({ sidebarWidth: input! }).sidebarWidth).toBe(expected!);
  }
  expect(clampSidebarWidth(NaN)).toBe(180);
  expect(parseConfig("tab-style = tree\nsidebar-width = Infinity\nsidebar-collapsed = maybe").issues).toHaveLength(3);
  expect(() => validateUserPatch({ sidebarWidth: Infinity })).toThrow();
  expect(() => validateUserPatch({ tabStyle: "tree" })).toThrow();
});
test("config preserves comments, unknown lines, order, quotes and CRLF", () => {
  const source = '# My setup\r\nreading-font-family = "A # Font" # Keep this\r\nfuture-key = x\r\nautosave = false\r\n';
  expect(serializeConfig(source, {})).toBe(source);
  const edited = serializeConfig(source, { readingFontFamily: "Iowan Old Style", autosave: true });
  expect(edited).toBe(source.replace('"A # Font"', '"Iowan Old Style"').replace('false', 'true'));
  expect(parseConfig(source).settings.readingFontFamily).toBe("A # Font");
  expect(parseConfig(edited).issues).toEqual([{ line: 3, key: "future-key", message: "Unknown key: future-key." }]);
  expect(parseConfig(serializeConfig("", configDefaults)).settings).toEqual(configDefaults);
});
test("invalid config values report their lines and use defaults", () => {
  const parsed = parseConfig('autosave = maybe\nreading-font-size = 0\nreading-line-height = Infinity\ntheme-light = github-dark\nreading-font-family = "bad\\nfont"\nmissing delimiter\nmode = "unclosed\n');
  expect(parsed.issues.map(issue => issue.line)).toEqual([1, 2, 3, 4, 5, 6, 7]);
  expect(parsed.settings).toEqual(configDefaults);
  expect(() => validateUserPatch({ contentWidth: -1 })).toThrow();
  expect(() => validateUserPatch({ recents: [] })).toThrow();
});
test("the config takes the words people type and says what a bad line needs", () => {
  const parsed = parseConfig("vim = On\nautosave = no\nappearance = Dark\n");
  expect(parsed.issues).toEqual([]);
  expect(parsed.settings).toMatchObject({ vim: true, autosave: false, theme: "dark" });
  expect(parseConfig("vim = maybe\nappearance = dim\nreading-font-size = 99\nfont-size = 12\ntheme = dark\nspelcheck = true").issues.map(issue => issue.message)).toEqual([
    "vim must be true or false.",
    "appearance must be system, light or dark.",
    "reading-font-size must be a number from 10 to 40.",
    "Unknown key: font-size. Did you mean reading-font-size?",
    "Unknown key: theme. Did you mean appearance?",
    "Unknown key: spelcheck. Did you mean spellcheck?",
  ]);
  expect(configProblem(parseConfig("a = 1\nvim = maybe").issues)).toBe("2 problems in the config. Line 1: Unknown key: a.");
});
test("paths respect XDG, Windows app data and isolated test profiles", () => {
  const input = { home: "/home/me", appData: "/app-data", env: {} };
  expect(configPath({ ...input, platform: "darwin" })).toBe(path.join("/home/me", ".config", "simplemd", "config"));
  expect(configPath({ ...input, platform: "linux", env: { XDG_CONFIG_HOME: "/xdg" } })).toBe(path.join("/xdg", "simplemd", "config"));
  expect(configPath({ ...input, platform: "win32" })).toBe(path.join("/app-data", "SimpleMD", "config"));
  expect(configPath({ ...input, platform: "darwin", env: { SMD_USER_DATA: "/isolated" } })).toBe(path.join("/isolated", "config"));
});
test("watcher follows atomic replacements, deletion and recreation; Settings merges the latest disk edit", async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "simplemd-config-"));
  const file = path.join(dir, "config");
  const store = new ConfigStore(file, configDefaults, () => {});
  const seen: string[] = [];
  store.watch(settings => seen.push(settings.readingStyle));
  const until = async (predicate: () => boolean) => {
    const deadline = Date.now() + 3000;
    while (!predicate()) { if (Date.now() > deadline) throw new Error("Watcher timed out"); await Bun.sleep(20); }
  };
  try {
    fs.writeFileSync(`${file}.tmp`, '# External\nreading-style = github\nunknown-key = keep\n');
    fs.renameSync(`${file}.tmp`, file);
    await until(() => seen.includes("github"));
    fs.appendFileSync(file, 'vim = true\n');
    expect(store.set({ autosave: false }).vim).toBe(true);
    expect(fs.readFileSync(file, "utf8")).toContain("unknown-key = keep");
    fs.unlinkSync(file);
    await until(() => seen.at(-1) === "editorial");
    expect(store.document.issues[0]?.message).toContain("Cannot read config");
    fs.writeFileSync(file, "reading-style = github\n");
    await until(() => seen.at(-1) === "github");
  } finally { store.close(); fs.rmSync(dir, { recursive: true, force: true }); }
});
test("the config is followed by events: nothing polls it and an unchanged file is not read again at launch", async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "simplemd-config-idle-"));
  const file = path.join(dir, "config");
  fs.writeFileSync(file, "reading-style = github\n");
  // The system can still report a write from a moment ago to a watcher that starts now.
  await Bun.sleep(400);
  const store = new ConfigStore(file, configDefaults, () => {});
  const polled = spyOn(fs, "watchFile"), opened = spyOn(fs, "openSync"), intervals = spyOn(globalThis, "setInterval"), timeouts = spyOn(globalThis, "setTimeout");
  const seen: string[] = [];
  try {
    store.watch(settings => seen.push(settings.readingStyle));
    // Launch reads the config once, in the constructor. Starting the watch costs a stat now and one more a moment later.
    expect(polled).not.toHaveBeenCalled();
    expect(intervals).not.toHaveBeenCalled();
    expect(timeouts).toHaveBeenCalledTimes(1);
    await Bun.sleep(700);
    expect(timeouts).toHaveBeenCalledTimes(1);
    expect(opened.mock.calls.filter(call => call[0] === file)).toHaveLength(0);
    expect(intervals).not.toHaveBeenCalled();
    expect(seen).toEqual([]);
    // An edit still arrives, as one read.
    fs.writeFileSync(file, "reading-style = editorial\n");
    const deadline = Date.now() + 3000;
    while (seen.at(-1) !== "editorial") { if (Date.now() > deadline) throw new Error("Watcher timed out"); await Bun.sleep(20); }
    expect(polled).not.toHaveBeenCalled();
    expect(intervals).not.toHaveBeenCalled();
  } finally { store.close(); polled.mockRestore(); opened.mockRestore(); intervals.mockRestore(); timeouts.mockRestore(); fs.rmSync(dir, { recursive: true, force: true }); }
});
test("an edit made between the first read and the start of the watch is not lost", async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "simplemd-config-gap-"));
  const file = path.join(dir, "config");
  const store = new ConfigStore(file, configDefaults, () => {});
  const seen: string[] = [];
  try {
    fs.writeFileSync(file, "reading-style = github\n# written before the watch began\n");
    store.watch(settings => seen.push(settings.readingStyle));
    const deadline = Date.now() + 3000;
    while (seen.at(-1) !== "github") { if (Date.now() > deadline) throw new Error("Watcher timed out"); await Bun.sleep(20); }
  } finally { store.close(); fs.rmSync(dir, { recursive: true, force: true }); }
});
test("a symlinked config is followed to its target", async () => {
  const linked = fs.mkdtempSync(path.join(os.tmpdir(), "simplemd-config-link-"));
  const elsewhere = fs.mkdtempSync(path.join(os.tmpdir(), "simplemd-config-target-"));
  const target = path.join(elsewhere, "dotfiles-config"), link = path.join(linked, "config");
  fs.writeFileSync(target, "reading-style = editorial\n");
  fs.symlinkSync(target, link);
  const store = new ConfigStore(link, configDefaults, () => {});
  const styles: string[] = [];
  try {
    store.watch(settings => styles.push(settings.readingStyle));
    // The edit happens in the target's folder. Nothing changes in the folder that holds the link.
    fs.writeFileSync(`${target}.tmp`, "reading-style = github\n");
    fs.renameSync(`${target}.tmp`, target);
    const deadline = Date.now() + 3000;
    while (styles.at(-1) !== "github") { if (Date.now() > deadline) throw new Error("Watcher timed out"); await Bun.sleep(20); }
  } finally { store.close(); fs.rmSync(linked, { recursive: true, force: true }); fs.rmSync(elsewhere, { recursive: true, force: true }); }
});
// The app runs on Node. Its folder watcher reports a removed folder, which the test runner's own does not.
test("under Node the watch survives its folder being removed and made again, and polls only while the config is missing", async () => {
  const work = fs.mkdtempSync(path.join(os.tmpdir(), "simplemd-config-node-"));
  try {
    const built = await Bun.build({ entrypoints: [path.resolve(import.meta.dir, "../src/main/config-store.ts"), path.resolve(import.meta.dir, "../src/shared/config-schema.ts")], outdir: work, target: "node", format: "esm", naming: "[name].mjs" });
    if (!built.success) throw new Error(built.logs.join("\n"));
    const harness = path.join(work, "check.mjs");
    fs.writeFileSync(harness, `
      import assert from "node:assert/strict";
      import fs from "node:fs";
      import path from "node:path";
      import { ConfigStore } from "./config-store.mjs";
      import { configDefaults } from "./config-schema.mjs";
      const dir = path.join(${JSON.stringify(work)}, "simplemd"), file = path.join(dir, "config");
      const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
      const until = async (predicate, message) => { const deadline = Date.now() + 5000; while (!predicate()) { if (Date.now() > deadline) throw new Error(message); await sleep(20); } };
      const store = new ConfigStore(file, configDefaults, () => {});
      fs.writeFileSync(file, "reading-style = github\\n");
      await sleep(400);
      let intervals = 0;
      const realInterval = globalThis.setInterval;
      globalThis.setInterval = (...args) => { intervals++; return realInterval(...args); };
      const seen = [];
      store.watch(settings => seen.push(settings.readingStyle), 100);
      await until(() => seen.at(-1) === "github", "The first edit was not seen");
      assert.equal(intervals, 0);
      fs.rmSync(dir, { recursive: true });
      await until(() => seen.at(-1) === "editorial", "The removed folder was not noticed");
      assert.match(store.document.issues[0]?.message ?? "", /Cannot read config/);
      // Only now, with the file missing, is anything on a timer.
      assert.equal(intervals, 1);
      fs.mkdirSync(dir);
      fs.writeFileSync(file, "reading-style = github\\nvim = true\\n");
      await until(() => seen.at(-1) === "github" && store.document.settings.vim === true, "The new folder was not followed");
      // The new folder is the one being watched: a later edit arrives too, and the timer is gone again.
      fs.writeFileSync(file, "reading-style = editorial\\n");
      await until(() => seen.at(-1) === "editorial" && store.document.issues.length === 0, "An edit in the new folder was not seen");
      assert.equal(intervals, 1);
      store.close();
    `);
    const child = Bun.spawn(["node", harness], { stdout: "pipe", stderr: "pipe" });
    const [exitCode, stderr] = await Promise.all([child.exited, new Response(child.stderr).text()]);
    expect(stderr).toBe("");
    expect(exitCode).toBe(0);
  } finally { fs.rmSync(work, { recursive: true, force: true }); }
}, 30_000);
test("duplicate keys update together without reordering; an unrelated patch retains invalid values", () => {
  const source = "autosave = true # first\nreading-font-size = wrong\nautosave = false # last";
  const next = serializeConfig(source, { autosave: true });
  expect(next).toBe(source.replace("false", "true"));
  expect(parseConfig(next).issues[0]?.key).toBe("reading-font-size");
});
test("legacy font and width migrate only when explicitly stored", async () => {
  const { migrateUserSettings } = await import("../src/main/config-store");
  const { sanitizeSettings, saveState, flushSettings } = await import("../src/main/settings-store");
  expect(migrateUserSettings(null, sanitizeSettings(null))).toEqual(configDefaults);
  const raw = { typeface: "sans", width: "wide", mode: "source", remoteImages: false };
  const migrated = migrateUserSettings(raw, sanitizeSettings(raw));
  expect(migrated.readingFontFamily).toBe("system-ui");
  expect(migrated.contentWidth).toBe(100);
  expect(migrated.remoteImages).toBe(false);
  expect(migrated.mode).toBe("source");
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "simplemd-state-"));
  try {
    const file = path.join(dir, "settings.json");
    saveState({ ...sanitizeSettings(raw), recents: ["note.md"], zoom: 1.2 }, file); flushSettings();
    expect(JSON.parse(fs.readFileSync(file, "utf8"))).toEqual({ recents: ["note.md"], zoom: 1.2, pinnedPaths: [] });
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});

test("config writes preserve symlinks and update their real targets", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-config-link-"));
  try {
    const target = path.join(dir, "target"); const file = path.join(dir, "config");
    fs.writeFileSync(target, "# Keep\nautosave = false\n", { mode: 0o640 }); fs.symlinkSync(target, file);
    const mode = fs.statSync(target).mode & 0o777;
    const store = new ConfigStore(file, configDefaults, () => {});
    store.set({ autosave: true }); store.close();
    expect(fs.lstatSync(file).isSymbolicLink()).toBe(true);
    expect(fs.readFileSync(target, "utf8")).toBe("# Keep\nautosave = true\n");
    expect(fs.statSync(target).mode & 0o777).toBe(mode);
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});
test("old typography values migrate once without changing other bytes or replacing a symlink", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-config-type-"));
  try {
    const target = path.join(dir, "dotfiles-config"), file = path.join(dir, "config");
    const receipt = path.join(dir, "profile", "type-defaults-v040");
    const source = "\uFEFF# café\r\n\tcontent-width  =  66 \t# reading\r\nwriting-font-family = \"system-ui\"\nwriting-font-size = 18\r\nwriting-font-size = 17\r\nwriting-line-height = 1.650\ncode-content-width = 100\r\nwriting-content-width = 66";
    const expected = "\uFEFF# café\r\n\tcontent-width  =  58 \t# reading\r\nwriting-font-family = Charter\nwriting-font-size = 18\r\nwriting-font-size = 19\r\nwriting-line-height = 1.68\ncode-content-width = 100\r\nwriting-content-width = 58";
    fs.writeFileSync(target, source, { mode: 0o640 });
    fs.symlinkSync(target, file, "file");
    const open = () => new ConfigStore(file, configDefaults, () => {}, receipt);
    const first = open();
    expect(first.typeDefaultsMigrated).toBe(true);
    expect(first.document.settings.writingFontSize).toBe(19);
    expect(fs.readFileSync(target, "utf8")).toBe(expected);
    expect(fs.lstatSync(file).isSymbolicLink()).toBe(true);
    if (process.platform !== "win32") expect(fs.statSync(target).mode & 0o777).toBe(0o640);
    first.set({ writingFontSize: 17 });
    const second = open();
    expect(second.typeDefaultsMigrated).toBe(false);
    expect(second.document.settings.writingFontSize).toBe(17);
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});

test("a fresh config uses its initial settings and never migrates later edits", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-config-fresh-"));
  try {
    const file = path.join(dir, "config"), receipt = path.join(dir, "type-defaults-v040");
    const open = () => new ConfigStore(file, configDefaults, () => {}, receipt);
    const first = open();
    expect(first.typeDefaultsMigrated).toBe(false);
    expect(first.document.settings).toEqual(configDefaults);
    first.set({ contentWidth: 66 });
    const second = open();
    expect(second.typeDefaultsMigrated).toBe(false);
    expect(second.document.settings.contentWidth).toBe(66);
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});

test("a config kept without its profile is never migrated", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-config-type-copied-"));
  try {
    const file = path.join(dir, "config"), receipt = path.join(dir, "type-defaults-v040");
    fs.writeFileSync(file, "writing-font-size = 17\n");
    expect(new ConfigStore(file, configDefaults, () => {}, receipt, false).typeDefaultsMigrated).toBe(false);
    expect(new ConfigStore(file, configDefaults, () => {}, receipt).typeDefaultsMigrated).toBe(false);
    expect(fs.readFileSync(file, "utf8")).toBe("writing-font-size = 17\n");
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});

test("an interrupted config replacement retries only while the original is untouched", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-config-type-interrupted-"));
  try {
    for (const edited of [false, true]) {
      const file = path.join(fs.realpathSync(dir), `config-${edited}`), receipt = `${file}.receipt`;
      const original = "content-width = 66\n";
      fs.writeFileSync(file, original);
      const open = () => new ConfigStore(file, configDefaults, () => {}, receipt);
      const rename = fs.renameSync;
      const interrupted = spyOn(fs, "renameSync").mockImplementation((from, to) => {
        if (to === file) throw new Error("Replacement interrupted");
        rename(from, to);
      });
      try { expect(open().typeDefaultsMigrated).toBe(false); }
      finally { interrupted.mockRestore(); }
      expect(fs.readFileSync(file, "utf8")).toBe(original);
      expect(fs.existsSync(receipt)).toBe(true);
      if (edited) fs.appendFileSync(file, "# Edited after the interruption\n");
      expect(open().typeDefaultsMigrated).toBe(!edited);
      expect(open().document.settings.contentWidth).toBe(edited ? 66 : 58);
    }
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});

for (const failure of ["parse error", "invalid UTF-8", "oversized", "read-only", "unwritable receipt"]) {
  test(`typography migration leaves the config intact after a ${failure}`, () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-config-type-failure-"));
    try {
      const file = path.join(dir, "config"), profile = path.join(dir, "profile"), receipt = path.join(profile, "type-defaults-v040");
      const valid = "content-width = 66\r\n";
      let original = Buffer.from(valid);
      if (failure === "parse error") original = Buffer.from(`${valid}writing-font-size = oops`);
      if (failure === "invalid UTF-8") original = Buffer.concat([original, Buffer.from([35, 255])]);
      if (failure === "oversized") original = Buffer.concat([original, Buffer.alloc(1_000_000, 35)]);
      fs.writeFileSync(file, original);
      if (failure === "read-only") fs.chmodSync(file, 0o444);
      if (failure === "unwritable receipt") fs.writeFileSync(profile, "");
      const open = () => new ConfigStore(file, configDefaults, () => {}, receipt);
      expect(open().typeDefaultsMigrated).toBe(false);
      expect(fs.readFileSync(file)).toEqual(original);
      if (failure === "read-only") fs.chmodSync(file, 0o600);
      if (failure === "unwritable receipt") fs.unlinkSync(profile);
      // Once skipped, a later edit is the user's choice. Nothing was recorded if the receipt could not be.
      const retried = failure === "unwritable receipt";
      fs.writeFileSync(file, valid);
      expect(open().typeDefaultsMigrated).toBe(retried);
      expect(fs.readFileSync(file, "utf8")).toBe(retried ? "content-width = 58\r\n" : valid);
    } finally { fs.rmSync(dir, { recursive: true, force: true }); }
  });
}

test("config rejects oversized files without parsing them", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-config-large-"));
  try {
    const file = path.join(dir, "config"); fs.writeFileSync(file, "#".repeat(1_000_000));
    const store = new ConfigStore(file, configDefaults, () => {});
    expect(store.document.issues[0]?.message).toContain("under 1 MB");
    expect(() => store.set({ autosave: false })).toThrow("under 1 MB"); store.close();
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});
test.skipIf(process.platform === "win32")("config rejects FIFO reads without blocking startup", async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-config-fifo-"));
  try {
    const file = path.join(dir, "config");
    const { execFileSync } = await import("node:child_process"); execFileSync("mkfifo", [file]);
    const source = `import {ConfigStore} from ${JSON.stringify(path.resolve(import.meta.dir, "../src/main/config-store.ts"))}; import {configDefaults} from ${JSON.stringify(path.resolve(import.meta.dir, "../src/shared/config-schema.ts"))}; const s = new ConfigStore(${JSON.stringify(file)}, configDefaults, () => {}); if (!s.document.issues[0]?.message.includes('regular file')) process.exit(2); s.close();`;
    const child = Bun.spawn([process.execPath, "-e", source], { stdout: "ignore", stderr: "pipe" });
    const timer = setTimeout(() => child.kill(), 2000);
    try { expect(await child.exited).toBe(0); } finally { clearTimeout(timer); }
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});

test("zen is session-only and old config cannot restore it", async () => {
  const { patchSettings, saveState, flushSettings } = await import("../src/main/settings-store");
  const current = sanitizeSettings({ zenMode: true });
  expect(current.zenMode).toBe(false);
  expect(parseConfig("zen-mode = true\n").issues).toEqual([]);
  expect(parseConfig("zen-mode = true\n").settings).not.toHaveProperty("zenMode");
  const zen = patchSettings(current, { zenMode: true });
  expect(zen.zenMode).toBe(true);
  expect(patchSettings(zen, { theme: "dark" }).zenMode).toBe(true);
  expect(serializeConfig("", zen)).not.toContain("zen-mode");
  expect(() => validateUserPatch({ zenMode: true })).toThrow();
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-zen-session-"));
  try {
    const file = path.join(dir, "settings.json"); saveState(zen, file); flushSettings();
    expect(JSON.parse(fs.readFileSync(file, "utf8"))).not.toHaveProperty("zenMode");
    expect(sanitizeSettings(JSON.parse(fs.readFileSync(file, "utf8"))).zenMode).toBe(false);
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});

for (const starts of [false, true]) test(`config changes apply and the directory watch recovers after ${starts ? "a runtime failure" : "a startup failure"}`, async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "simplemd-config-retry-"));
  const file = path.join(dir, "config");
  const store = new ConfigStore(file, configDefaults, () => {});
  const seen: boolean[] = [];
  let available = starts;
  let armed: fs.FSWatcher | undefined;
  const watch = fs.watch.bind(fs);
  const fault = spyOn(fs, "watch").mockImplementation(((...args: Parameters<typeof watch>) => {
    if (!available) throw new Error("injected watcher failure");
    return armed = watch(...args);
  }) as typeof fs.watch);
  const intervals = spyOn(globalThis, "setInterval");
  const until = async (predicate: () => boolean) => {
    const deadline = Date.now() + 3000;
    while (!predicate()) {
      if (Date.now() > deadline) throw new Error("Config watch recovery timed out");
      await Bun.sleep(20);
    }
  };
  try {
    store.watch(settings => seen.push(settings.remoteImages), 100);
    if (starts) {
      expect(intervals).not.toHaveBeenCalled();
      available = false;
      const attempts = fault.mock.calls.length;
      armed!.emit("error", new Error("injected watcher failure"));
      await until(() => fault.mock.calls.length > attempts);
    }
    expect(intervals).toHaveBeenCalledTimes(1);
    fs.writeFileSync(`${file}.new`, "remote-images = false\n");
    fs.renameSync(`${file}.new`, file);
    await until(() => seen.at(-1) === false);
    const previous = armed;
    available = true;
    await until(() => !!armed && armed !== previous);
    fs.writeFileSync(file, "remote-images = true\n");
    await until(() => seen.at(-1) === true);
    expect(seen).toEqual([false, true]);
    expect(intervals).toHaveBeenCalledTimes(1);
  } finally {
    store.close(); intervals.mockRestore(); fault.mockRestore();
    fs.rmSync(dir, { recursive: true, force: true });
  }
});
