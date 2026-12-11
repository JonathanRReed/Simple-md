import { afterEach, expect, spyOn, test } from "bun:test";
import fs from "node:fs";
import { EventEmitter } from "node:events";
import os from "node:os";
import path from "node:path";
import { DocumentRegistry } from "../src/main/document-registry";
import { PROBE, probeAction, type DocumentSession, type ProbeInput } from "../src/main/document-session";
import * as files from "../src/main/files";
import { ENCODING_NOTICE, readDocument, watchDocument } from "../src/main/files";
import { makeRevisionId, type DiskChange } from "../src/shared/types";

const dirs: string[] = [], registries: DocumentRegistry[] = [];
const timing = { ...PROBE };
afterEach(async () => {
  Object.assign(PROBE, timing);
  for (const registry of registries.splice(0)) registry.dispose();
  for (const dir of dirs.splice(0)) await fs.promises.rm(dir, { recursive: true, force: true });
});
async function until(check: () => boolean, tries = 400) {
  for (let i = 0; i < tries; i++) { if (check()) return; await Bun.sleep(10); }
  expect(check()).toBe(true);
}
/** Writes a version that was finished a while ago, so the quiet time is not what a test waits for. */
function writeOld(file: string, data: string | Buffer, secondsAgo = 5) {
  fs.writeFileSync(file, data);
  const at = Date.now() / 1000 - secondsAgo - Math.random();
  fs.utimesSync(file, at, at);
}
/** Stands in for the folder watcher: the test decides when an event or the settle time arrives. */
function events() {
  const state = { settled() {}, hint() {}, rename(_file?: string) {}, fail(_error: unknown) {}, follows: [] as boolean[], opened: 0, closed: 0, refuse: 0 };
  const source: typeof watchDocument = (_file, changed, _delay, options = {}) => {
    if (state.refuse-- > 0) throw new Error("watch refused");
    state.opened++;
    state.settled = changed; state.hint = () => options.hint?.(); state.fail = error => options.failed?.(error);
    state.rename = file => { options.renamed?.(file); state.hint(); };
    return { close() { state.closed++; }, follow(on) { state.follows.push(on); } };
  };
  return { state, source };
}

test("an unavailable note skips sibling scans on recheck but follows a later rename", async () => {
  const { dir, file, doc, state } = await fixture();
  const parked = path.join(await fs.promises.mkdtemp(path.join(dir, "parked-")), "parked.md");
  await fs.promises.rename(file, parked);
  state.settled(); await doc.checked();
  expect(doc.diskChange?.kind).toBe("unavailable");
  const list = spyOn(fs.promises, "readdir");
  try {
    doc.revalidate(); await doc.checked();
    doc.revalidate(); await doc.checked();
    expect(list).not.toHaveBeenCalled();
  } finally { list.mockRestore(); }
  const renamed = path.join(dir, "renamed.md");
  await fs.promises.rename(parked, renamed);
  state.rename(renamed);
  await until(() => doc.path === renamed);
});

test("watch events work before first paint and network polling starts after it", async () => {
  const { file, doc, changes, state } = await fixture();
  const eligibility = spyOn(files, "needsFilePolling").mockResolvedValue(true);
  const interval = spyOn(globalThis, "setInterval");
  const painted = Promise.withResolvers<void>();
  try {
    doc.pollingReady = painted.promise;
    doc.watch(change => changes.push(change));
    doc.follow(true);
    writeOld(file, "B");
    state.settled(); await doc.checked();
    expect(texts(changes)).toEqual(["B"]);
    expect(eligibility).not.toHaveBeenCalled();
    painted.resolve();
    await until(() => interval.mock.calls.some(([, ms]) => ms === 4000));
    expect(eligibility).toHaveBeenCalledWith(file);
    const [poll] = interval.mock.calls.find(([, ms]) => ms === 4000)!;
    writeOld(file, "C");
    if (typeof poll !== "function") throw new Error("Expected a polling callback.");
    poll(); await doc.checked();
    expect(texts(changes)).toEqual(["B", "C"]);
  } finally { painted.resolve(); eligibility.mockRestore(); interval.mockRestore(); }
});
async function fixture(text = "A", signed = false) {
  const dir = await fs.promises.mkdtemp(path.join(fs.realpathSync(os.tmpdir()), "smd-order-")); dirs.push(dir);
  const file = path.join(dir, "note.md"); writeOld(file, text);
  const registry = new DocumentRegistry(); registries.push(registry);
  const doc = registry.create(file, text, "read"), changes: DiskChange[] = [], { state, source } = events();
  // This fixture owns the event order. Registry-driven rechecks have their own test.
  doc.onWatchersChanged = undefined;
  if (signed) doc.diskSignature = (await readDocument(file)).signature;
  doc.watch(change => changes.push(change), source);
  await doc.checked();
  return { dir, file, registry, doc, changes, state };
}
const texts = (changes: DiskChange[]) => changes.flatMap(change => change.kind === "text" ? [change.text] : []);
// Another test file may have left its own spy on the same function. Count on top of it, without calling ourselves.
const beneath = <T extends (...args: never[]) => unknown>(method: T): T =>
  (method as T & { getMockImplementation?: () => T | undefined }).getMockImplementation?.() ?? method.bind(fs.promises) as T;
async function counting<T>(files: string[], work: () => Promise<T>) {
  const open = beneath(fs.promises.open), stat = beneath(fs.promises.stat), watched = new Set(files);
  let opens = 0, stats = 0;
  const openHook = spyOn(fs.promises, "open").mockImplementation(((...args: Parameters<typeof open>) => { if (watched.has(String(args[0]))) opens++; return open(...args); }) as typeof fs.promises.open);
  const statHook = spyOn(fs.promises, "stat").mockImplementation(((...args: Parameters<typeof stat>) => { if (watched.has(String(args[0]))) stats++; return stat(...args); }) as typeof fs.promises.stat);
  try { const result = await work(); return { result, opens, stats }; } finally { openHook.mockRestore(); statHook.mockRestore(); }
}

test("each look at a watched file reads only when it is safe and useful", () => {
  const look = (input: Partial<ProbeInput>) => probeAction({ settled: false, changed: true, size: 10, previousSize: 10, age: 1000, sinceReport: Infinity, pending: 0, ...input });
  // Nothing new costs nothing, on either look.
  expect(look({ changed: false })).toEqual({ read: false });
  expect(look({ changed: false, settled: true })).toEqual({ read: false });
  // An early look reads a finished write at once.
  expect(look({})).toEqual({ read: true, early: true });
  // A write from moments ago waits out the quiet time, on both looks.
  expect(look({ age: 5 })).toEqual({ read: false, retry: PROBE.quiet - 5, settled: false });
  expect(look({ age: 5, settled: true })).toEqual({ read: false, retry: PROBE.quiet - 5, settled: true });
  expect(look({ age: PROBE.quiet, settled: true })).toEqual({ read: true, early: false });
  // An emptied file is left to the settled look, which reads whatever is there.
  expect(look({ size: 0 })).toEqual({ read: false, retry: PROBE.settle, settled: true });
  expect(look({ size: 0, previousSize: 0 })).toEqual({ read: true, early: true });
  expect(look({ size: 0, settled: true })).toEqual({ read: true, early: false });
  // Early reports keep a distance from each other.
  expect(look({ sinceReport: 40 })).toEqual({ read: false, retry: PROBE.gap - 40, settled: false });
  // Coarse timestamps cannot show a change, so only the settled look reads, as every look once did.
  expect(look({ changed: undefined })).toEqual({ read: false });
  expect(look({ changed: undefined, settled: true, age: 0 })).toEqual({ read: true, early: false });
  // A clock far ahead of ours cannot time the last write.
  expect(look({ age: -5000 })).toEqual({ read: false, retry: PROBE.settle, settled: true });
  expect(look({ age: -5000, settled: true })).toEqual({ read: true, early: false });
  // A missing file has no last write to wait for: the settled look goes on to find it gone.
  expect(look({ age: Infinity, size: 0, settled: true })).toEqual({ read: true, early: false });
  // Live follow: a writer that never pauses is read once the update has waited long enough, and no later.
  expect(look({ age: 1, maxWait: 120, pending: 119 })).toEqual({ read: false, retry: 1, settled: false });
  expect(look({ age: 1, maxWait: 120, pending: 120 })).toEqual({ read: true, early: true });
  expect(look({ age: 1, maxWait: 120, pending: 0 })).toEqual({ read: false, retry: PROBE.quiet - 1, settled: false });
  expect(look({ age: 1, pending: 5000 })).toEqual({ read: false, retry: PROBE.quiet - 1, settled: false });
});

test("one write is reported once: the early look reports it and the settled look adds nothing", async () => {
  const { file, doc, changes, state } = await fixture();
  doc.follow(true); await doc.checked();
  writeOld(file, "B");
  state.hint(); await doc.checked();
  expect(texts(changes)).toEqual(["B"]);
  const signed = (await readDocument(file)).signature !== undefined;
  // The settle time arrives for the same write. Stat proves there is nothing new, so nothing is read or reported.
  const settled = await counting([file], async () => { state.settled(); await doc.checked(); state.hint(); await doc.checked(); });
  expect(texts(changes)).toEqual(["B"]);
  if (signed) expect(settled).toMatchObject({ opens: 0, stats: 2 });
  // Accepting what the watcher already read needs no second read either.
  const accepted = await counting([file], () => doc.acceptDisk("B", true));
  expect(accepted.result).toBe(true);
  if (signed) expect(accepted.opens).toBe(0);
  expect(doc.diskText).toBe("B");
  expect(doc.conflict).toBe(false);
  // The next write is a new report.
  writeOld(file, "C");
  state.settled(); await doc.checked();
  expect(texts(changes)).toEqual(["B", "C"]);
});

test("a file written moments ago is not read until it has been quiet", async () => {
  const { file, doc, changes, state } = await fixture();
  fs.writeFileSync(file, "half of the new");
  // Hold the clock just after the last write, as if every look came 5 ms behind the writer.
  const clock = spyOn(Date, "now").mockImplementation(() => Math.ceil(fs.statSync(file).mtimeMs) + 5);
  try {
    const looks = await counting([file], async () => {
      state.hint(); await doc.checked();
      state.settled(); await doc.checked();
      await Bun.sleep(3 * PROBE.quiet); await doc.checked();
    });
    expect(changes).toEqual([]);
    expect(looks.opens).toBe(0);
    fs.writeFileSync(file, "half of the new text, now complete");
  } finally { clock.mockRestore(); }
  await until(() => changes.length > 0);
  expect(texts(changes)).toEqual(["half of the new text, now complete"]);
});

test("an emptied file and a half-written character are left to the settled look", async () => {
  PROBE.settle = 60_000;
  const { file, doc, changes, state } = await fixture("A");
  doc.follow(true); await doc.checked();
  writeOld(file, "");
  state.hint(); await doc.checked();
  expect(changes).toEqual([]);
  // The writer that truncated the file now writes it. The first bytes end inside a multibyte character.
  const complete = Buffer.from("café \u{1F600} done\n");
  writeOld(file, complete.subarray(0, 4));
  state.hint(); await doc.checked();
  writeOld(file, complete.subarray(0, 8));
  state.hint(); await doc.checked();
  expect(changes).toEqual([]);
  writeOld(file, complete);
  state.hint(); await doc.checked();
  expect(changes).toEqual([{ kind: "text", text: complete.toString("utf8"), readOnlyReason: undefined, message: undefined }]);
  // Only the settled look may conclude that a file is not text, or that it is empty.
  writeOld(file, complete.subarray(0, 4));
  state.settled(); await doc.checked();
  expect(changes.at(-1)).toMatchObject({ kind: "text", readOnlyReason: ENCODING_NOTICE });
  writeOld(file, "");
  state.settled(); await doc.checked();
  expect(changes.at(-1)).toMatchObject({ kind: "text", text: "", readOnlyReason: undefined });
});

test("an encoding snapshot cannot replace local edits automatically or accept a newer write", async () => {
  const { file, doc, changes, state } = await fixture();
  doc.edit("My unsaved edit", makeRevisionId(1));
  writeOld(file, Buffer.from([0xff]));
  state.settled(); await doc.checked();
  const first = changes.at(-1);
  if (first?.kind !== "text" || first.changeId === undefined) throw new Error("Expected an encoding snapshot.");
  expect(await doc.acceptDisk(first.changeId, true, doc.revisionId)).toBe(false);
  expect(doc.text).toBe("My unsaved edit");
  expect(doc.dirty).toBe(true);

  writeOld(file, Buffer.from([0xff, 0xff]));
  expect(await doc.acceptDisk(first.changeId, false, doc.revisionId)).toBe(false);
  expect(doc.text).toBe("My unsaved edit");
  const latest = changes.at(-1);
  if (latest?.kind !== "text" || latest.changeId === undefined) throw new Error("Expected a newer encoding snapshot.");
  expect(latest.changeId).not.toBe(first.changeId);
  expect(await doc.acceptDisk(latest.changeId, false, doc.revisionId)).toBe(makeRevisionId(2));
  expect(doc.text).toBe("\uFFFD\uFFFD");
  expect(doc.dirty).toBe(false);
  expect(fs.readFileSync(file)).toEqual(Buffer.from([0xff, 0xff]));
});

test("rapid rewrites end on the final text and never report a text that was not written", async () => {
  const { file, doc, changes, state } = await fixture();
  const written = new Set<string>();
  for (let i = 0; i < 40; i++) {
    const text = `revision ${i}\n${"line\n".repeat(i * 20)}`;
    written.add(text); writeOld(file, text);
    state.hint();
    if (i % 7 === 0) await Bun.sleep(1);
  }
  state.settled();
  await until(() => texts(changes).at(-1) === `revision 39\n${"line\n".repeat(780)}`);
  await doc.checked();
  const reported = texts(changes);
  expect(reported.every(text => written.has(text))).toBe(true);
  expect(new Set(reported).size).toBe(reported.length);
  expect(reported.length).toBeLessThanOrEqual(40);
  expect(changes.every(change => change.kind === "text" && !change.readOnlyReason)).toBe(true);
});

test("a hidden document waits for a streaming writer and a visible one follows it without torn text", async () => {
  PROBE.settle = 60_000;
  const { file, doc, changes, state } = await fixture("start\n");
  if ((await readDocument(file)).signature === undefined) return; // Whole-millisecond timestamps: only the settled look reads.
  const line = Buffer.from("café \u{1F600} stream\n");
  const fd = fs.openSync(file, "a");
  // The test owns the clock, so a slow machine cannot make the writer seem to pause. Each write is stamped 4 ms after
  // the one before, and every look comes 5 ms behind the latest write: the file never looks quiet.
  let written = Date.now() - 5000;
  const clock = spyOn(Date, "now").mockImplementation(() => written + 5);
  try {
    // No look is running when a write and its time stamp land, because each write waits for the looks it caused.
    const write = async (bytes: Buffer) => {
      fs.writeSync(fd, bytes); written += 4; fs.futimesSync(fd, written / 1000, written / 1000);
      state.hint(); await doc.checked();
    };
    const stream = async (lines: number) => {
      // Each line arrives in two writes that split a multibyte character.
      for (let i = 0; i < lines; i++) { await write(line.subarray(0, 4)); await write(line.subarray(4)); }
    };
    await stream(50);
    expect(changes).toEqual([]);
    doc.follow(true);
    expect(state.follows).toEqual([true]);
    // Coming into view looks at the file once more. That look finds the writer still busy.
    await doc.checked();
    expect(changes).toEqual([]);
    // 880 ms of writing, by the test's clock.
    await stream(110);
    const during = texts(changes);
    expect(during.length).toBeGreaterThanOrEqual(2);
    // Updates are spaced by the maximum wait of 120 ms, not one per write.
    expect(during.length).toBeLessThanOrEqual(9);
    const whole = fs.readFileSync(file);
    for (const [index, change] of changes.entries()) {
      expect(change.kind === "text" && change.readOnlyReason).toBeFalsy();
      const bytes = Buffer.from(during[index]!, "utf8");
      expect(during[index]!.includes("\uFFFD")).toBe(false);
      expect(whole.subarray(0, bytes.length).equals(bytes)).toBe(true);
      if (index) expect(bytes.length).toBeGreaterThan(Buffer.byteLength(during[index - 1]!));
    }
    doc.follow(false);
    expect(state.follows).toEqual([true, false]);
  } finally { clock.mockRestore(); fs.closeSync(fd); }
  // The writer is done. The settled look reports the complete file.
  PROBE.settle = timing.settle;
  const at = Date.now() / 1000 - 5; fs.utimesSync(file, at, at);
  state.settled();
  await until(() => texts(changes).at(-1) === fs.readFileSync(file, "utf8"));
});

test("a followed document follows the file that takes over its name", async () => {
  if (process.platform === "win32") return;
  const { file, doc, changes, state } = await fixture();
  doc.follow(true);
  writeOld(file, "B"); state.hint(); await doc.checked();
  expect(state.follows).toEqual([true]);
  writeOld(`${file}.swap`, "C"); fs.renameSync(`${file}.swap`, file);
  state.hint();
  // The second report keeps its distance from the first, so it arrives a moment later.
  await until(() => texts(changes).length === 2);
  expect(texts(changes)).toEqual(["B", "C"]);
  expect(state.follows).toEqual([true, true]);
});

test("looking at 50 open documents again costs one stat each and reads only the one that changed", async () => {
  const dir = await fs.promises.mkdtemp(path.join(fs.realpathSync(os.tmpdir()), "smd-fifty-")); dirs.push(dir);
  const registry = new DocumentRegistry(); registries.push(registry);
  const docs: { file: string; doc: DocumentSession; changes: DiskChange[]; state: ReturnType<typeof events>["state"] }[] = [];
  for (let i = 0; i < 50; i++) {
    const file = path.join(dir, `note-${i}.md`); writeOld(file, `note ${i}`);
    const opened = await readDocument(file);
    const doc = registry.create(file, opened.text, "read"), changes: DiskChange[] = [], { state, source } = events();
    doc.diskSignature = opened.signature;
    docs.push({ file, doc, changes, state });
    if (i === 0 && opened.signature === undefined) return; // Whole-millisecond timestamps: every look reads, as before.
    // Opening already read the file. Starting to watch it does not read it again.
    const started = await counting([file], async () => { doc.watch(change => changes.push(change), source); await doc.checked(); });
    expect(started).toMatchObject({ opens: 0, stats: 1 });
  }
  const files = docs.map(entry => entry.file), settle = () => Promise.all(docs.map(entry => entry.doc.checked()));
  await Bun.sleep(150); await settle(); // Let the look that follows the last watcher start pass.
  const unchanged = await counting(files, async () => { registry.revalidate(); await settle(); });
  expect(unchanged).toMatchObject({ opens: 0, stats: 50 });
  expect(docs.every(entry => entry.changes.length === 0)).toBe(true);
  // An event for one file was lost. The next look finds it.
  writeOld(docs[17]!.file, "rewritten while no one was told");
  const healed = await counting(files, async () => { registry.revalidate(); await settle(); });
  expect(healed).toMatchObject({ opens: 1, stats: 51 });
  expect(docs.map(entry => entry.changes.length).reduce((a, b) => a + b, 0)).toBe(1);
  expect(texts(docs[17]!.changes)).toEqual(["rewritten while no one was told"]);
  // Closing one watcher can cost the others an event, so every remaining document is looked at again shortly after.
  writeOld(docs[3]!.file, "changed as another tab closed");
  const afterClose = await counting(files, async () => { registry.remove(docs[40]!.doc.documentId); await until(() => docs[3]!.changes.length === 1); await settle(); });
  expect(afterClose.stats).toBeGreaterThanOrEqual(49);
  expect(afterClose.opens).toBe(1);
});

test("a watcher that cannot start or that fails is replaced, and the file is still looked at meanwhile", async () => {
  const dir = await fs.promises.mkdtemp(path.join(fs.realpathSync(os.tmpdir()), "smd-rearm-")); dirs.push(dir);
  const file = path.join(dir, "note.md"); writeOld(file, "A");
  const registry = new DocumentRegistry(); registries.push(registry);
  const doc = registry.create(file, "A", "read"), changes: DiskChange[] = [], { state, source } = events();
  const quiet = spyOn(console, "error").mockImplementation(() => {});
  try {
    state.refuse = 1;
    doc.watch(change => changes.push(change), source);
    await doc.checked();
    expect(state.opened).toBe(0);
    // No watcher yet: focus and tab activation still find the change.
    writeOld(file, "B");
    registry.revalidate(); await doc.checked();
    expect(texts(changes)).toEqual(["B"]);
    await until(() => state.opened === 1);
    // The running watcher reports an error, as Windows does when the folder goes away.
    state.fail(new Error("EPERM"));
    expect(state.closed).toBe(1);
    writeOld(file, "C");
    await until(() => state.opened === 2);
    await until(() => texts(changes).at(-1) === "C");
    expect(quiet).toHaveBeenCalledTimes(2);
  } finally { quiet.mockRestore(); }
}, 20_000);

test("the folder watcher filters unrelated names before hinting and settles for a matching or unknown filename", async () => {
  const dir = await fs.promises.mkdtemp(path.join(fs.realpathSync(os.tmpdir()), "smd-names-")); dirs.push(dir);
  const file = path.join(dir, "café readme.md".normalize("NFC"));
  const events = Object.assign(new EventEmitter(), { close() {} });
  const watch = spyOn(fs, "watch").mockImplementation((_folder, listener) => {
    if (typeof listener !== "function") throw new Error("Expected a folder watch callback");
    events.on("change", listener);
    return events as fs.FSWatcher;
  });
  let hints = 0, settles = 0;
  let watcher: ReturnType<typeof watchDocument> | undefined;
  try {
    watcher = watchDocument(file, () => settles++, 20, { hint: () => hints++, lead: 5 });
    events.emit("change", "rename", "other.txt");
    await Bun.sleep(30);
    expect(hints).toBe(0);
    expect(settles).toBe(0);
    events.emit("change", "change", "Café README.md".normalize("NFD"));
    await until(() => hints === 1 && settles === 1);
    events.emit("change", "change", null);
    await until(() => hints === 2 && settles === 2);
  } finally { watcher?.close(); watch.mockRestore(); }
});

test("real watcher events report each completed write exactly once", async () => {
  const dir = await fs.promises.mkdtemp(path.join(fs.realpathSync(os.tmpdir()), "smd-real-")); dirs.push(dir);
  const file = path.join(dir, "note.md"); fs.writeFileSync(file, "start");
  const registry = new DocumentRegistry(); registries.push(registry);
  const doc = registry.create(file, "start", "read"), changes: DiskChange[] = [];
  doc.watch(change => { changes.push(change); if (change.kind === "text") void doc.acceptDisk(change.text, true); });
  await Bun.sleep(200);
  const written: string[] = [];
  for (let i = 0; i < 6; i++) {
    const text = `revision ${i}`; written.push(text);
    if (i % 2) { fs.writeFileSync(`${file}.swap`, text); fs.renameSync(`${file}.swap`, file); } else fs.writeFileSync(file, text);
    await until(() => texts(changes).at(-1) === text);
    await Bun.sleep(2 * PROBE.settle + 60);
  }
  expect(texts(changes)).toEqual(written);
  expect(doc.conflict).toBe(false);
});

test("a hidden tab never opens a valid UTF-8 prefix during a 50 ms truncate-and-write pause", async () => {
  const { file, doc, changes, state } = await fixture("original\n", true);
  const fd = fs.openSync(file, "w");
  try {
    fs.writeSync(fd, "# Prefix\n");
    let now = Math.ceil(fs.statSync(file).mtimeMs) + 50;
    const clock = spyOn(Date, "now").mockImplementation(() => now);
    try {
      const paused = await counting([file], async () => { state.hint(); await doc.checked(); });
      expect(texts(changes)).toEqual([]);
      expect(paused.opens).toBe(0);
      fs.writeSync(fd, "final paragraph\n");
      now = Math.ceil(fs.statSync(file).mtimeMs) + PROBE.settle + 1;
      const settled = await counting([file], async () => { state.settled(); await doc.checked(); });
      expect(texts(changes)).toEqual(["# Prefix\nfinal paragraph\n"]);
      expect(settled.opens).toBe(1);
    } finally { clock.mockRestore(); }
  } finally { fs.closeSync(fd); }
});

test("registry revalidation waits for a recreated hidden file to settle", async () => {
  const { file, doc, registry, changes, state } = await fixture("original\n", true);
  fs.unlinkSync(file);
  state.settled(); await doc.checked();
  expect(changes.map(change => change.kind)).toEqual(["unavailable"]);

  fs.writeFileSync(file, "# Prefix\n");
  let now = Math.ceil(fs.statSync(file).mtimeMs) + 50;
  const clock = spyOn(Date, "now").mockImplementation(() => now);
  try {
    const paused = await counting([file], async () => { registry.revalidate(); await doc.checked(); });
    expect(texts(changes)).toEqual([]);
    expect(paused.opens).toBe(0);

    fs.appendFileSync(file, "final paragraph\n");
    now = Math.ceil(fs.statSync(file).mtimeMs) + PROBE.settle + 1;
    const settled = await counting([file], async () => { registry.revalidate(); await doc.checked(); });
    expect(texts(changes)).toEqual(["# Prefix\nfinal paragraph\n"]);
    expect(settled.opens).toBe(1);
  } finally { clock.mockRestore(); }
});
