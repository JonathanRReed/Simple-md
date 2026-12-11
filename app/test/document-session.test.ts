import { afterEach, expect, spyOn, test } from "bun:test";
import { execFileSync } from "node:child_process";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { DocumentRegistry } from "../src/main/document-registry";
import { ENCODING_NOTICE, readDocument } from "../src/main/files";
import { makeRevisionId } from "../src/shared/types";
import { publishEdit } from "../src/renderer/edit-sync";

const registries: DocumentRegistry[] = [];
const dirs: string[] = [];
function registry() { const value = new DocumentRegistry(); registries.push(value); return value; }
afterEach(async () => {
  for (const value of registries.splice(0)) value.dispose();
  for (const dir of dirs.splice(0)) await fs.rm(dir, { recursive: true, force: true });
});
async function directory() { const dir = await fs.mkdtemp(path.join(os.tmpdir(), "smd-sessions-")); dirs.push(dir); return dir; }
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => { resolve = done; });
  return { promise, resolve };
}

test("registry retains independent sessions and never reuses a removed identity", () => {
  const docs = registry();
  const a = docs.create(null, "A"), b = docs.create(null, "B");
  expect(docs.get(a.documentId)).toBe(a);
  expect(docs.get(b.documentId)).toBe(b);
  docs.remove(a.documentId);
  expect(docs.get(a.documentId)).toBeUndefined();
  expect(docs.get(b.documentId)).toBe(b);
  expect(docs.create(null, "C").documentId).not.toBe(a.documentId);
});

test("a missing edit requests the newest exact snapshot and a late edit cannot overwrite it", async () => {
  const dir = await directory();
  const file = path.join(dir, "mixed.md");
  const original = "\uFEFF# A\r\n😀\rone\ntwo";
  await fs.writeFile(file, original);
  const doc = registry().create(file, original);
  const r0 = makeRevisionId(0), r1 = makeRevisionId(1), r2 = makeRevisionId(2);
  const first = { baseRevision: r0, baseLength: original.length, changes: [{ from: 4, to: 4, insert: "!" }] };
  const expected = "\uFEFF# A!\r\n😀\rone\nTWo";
  const missing = deferred<boolean>();
  let latest = r1;
  const delayed = publishEdit(async change => {
    if (typeof change === "string") throw new Error("A stale sender attempted a reset");
    return missing.promise;
  }, "\uFEFF# A!\r\n😀\rone\ntwo", r0, first.changes, () => latest === r1);
  latest = r2;
  let snapshots = 0;
  const accepted = await publishEdit(async change => {
    if (typeof change === "string") {
      snapshots++;
      return doc.edit(change, r2);
    }
    expect(doc.editDelta(change, r2)).toBe(false);
    expect(doc.text).toBe(original);
    return false;
  }, expected, r1, [{ from: expected.length - 3, to: expected.length - 1, insert: "TW" }], () => latest === r2);
  missing.resolve(doc.editDelta(first, r1));
  expect(await delayed).toBe(false);
  expect(accepted).toBe(true);
  expect(snapshots).toBe(1);
  expect(doc.recoveryText).toBe(expected);
  expect(doc.editDelta({ baseRevision: r2, baseLength: expected.length, changes: [{ from: 3, to: 6, insert: "" }, { from: 5, to: 7, insert: "" }] }, makeRevisionId(3))).toBe(false);
  expect(doc.revisionId).toBe(r2);
  expect(await doc.save(file, r2, false)).not.toBeNull();
  expect(await fs.readFile(file)).toEqual(Buffer.from(expected));
});

test("a slow main is not given a second copy, and a delta built on other text is replaced whole", async () => {
  const doc = registry().create(null, "old");
  const r1 = makeRevisionId(1), r2 = makeRevisionId(2);
  const reply = deferred<boolean>();
  let sends = 0;
  const slow = publishEdit(() => { sends++; return reply.promise; }, "older", doc.revisionId, [{ from: 3, to: 3, insert: "er" }], () => true);
  await Bun.sleep(1100);
  reply.resolve(true);
  expect(await slow).toBe(true);
  expect(sends).toBe(1);

  expect(doc.edit("drifted", r1)).toBe(true);
  expect(await publishEdit(async change => typeof change === "string" ? doc.edit(change, r2) : doc.editDelta(change, r2),
    "older!", r1, [{ from: 5, to: 5, insert: "!" }], () => true)).toBe(true);
  expect(doc.text).toBe("older!");
});

test("retired render paths are released after replacement, Save As, and Move", async () => {
  const released: (string | null)[] = [];
  const docs = new DocumentRegistry(undefined, file => released.push(file));
  registries.push(docs);
  const dir = await directory();
  const old = path.join(dir, "old.md");
  const original = path.join(dir, "original.md");
  const copy = path.join(dir, "copy.md");
  const moved = path.join(dir, "moved.md");
  const replaced = docs.create(old, "old");
  const samePath = docs.create(old, "old");
  const doc = docs.create(original, "body");

  docs.remove(replaced.documentId);
  expect(released).toEqual([]);
  docs.remove(samePath.documentId);
  expect(released).toEqual([old]);
  await doc.save(copy, doc.revisionId, true);
  expect(released).toEqual([old, original]);
  await doc.move(moved);
  expect(released).toEqual([old, original, copy]);
  docs.remove(doc.documentId);
  expect(released).toEqual([old, original, copy, moved]);
});

test("an old render reply after a newer edit cannot replace the current preview", async () => {
  const doc = registry().create(null, "old");
  const oldRevision = doc.revisionId, late = deferred<string>();
  let preview: string;
  const old = doc.render(oldRevision, () => late.promise).then((value) => { preview = value; });
  const outcome = old.catch((error: unknown) => error);
  expect(doc.edit("new", makeRevisionId(1))).toBe(true);
  preview = await doc.render(doc.revisionId, async () => "new preview");
  late.resolve("old preview");
  expect(await outcome).toBeInstanceOf(Error);
  expect(preview).toBe("new preview");
  expect(doc.edit("old", oldRevision)).toBe(false);
  expect(doc.edit("different text", doc.revisionId)).toBe(false);
  expect(doc.text).toBe("new");
});

test("removing a session rejects its pending render without affecting another session", async () => {
  const docs = registry(), a = docs.create(null, "A"), b = docs.create(null, "B");
  const late = deferred<string>();
  const rendering = a.render(a.revisionId, () => late.promise);
  const outcome = rendering.catch((error: unknown) => error);
  docs.remove(a.documentId);
  late.resolve("A");
  expect(await outcome).toBeInstanceOf(Error);
  expect(await b.render(b.revisionId, async () => "B")).toBe("B");
});

test("two sessions save independent exact bytes and disk revisions at once", async () => {
  const dir = await directory();
  const aPath = path.join(dir, "a.md"), bPath = path.join(dir, "b.md");
  const aSource = "\uFEFF# A\r\nfirst\rsecond\nlast", bSource = "# B\r\nother\r\n";
  await Promise.all([fs.writeFile(aPath, aSource), fs.writeFile(bPath, bSource)]);
  const docs = registry();
  const a = docs.create(aPath, (await readDocument(aPath)).text), b = docs.create(bPath, (await readDocument(bPath)).text);
  a.edit(aSource + "!", makeRevisionId(1));
  a.edit(aSource + "!!", makeRevisionId(2));
  b.edit(bSource + "B", makeRevisionId(1));
  const results = await Promise.all([a.save(aPath, a.revisionId), b.save(bPath, b.revisionId)]);
  expect(results.every(Boolean)).toBe(true);
  expect(await fs.readFile(aPath)).toEqual(Buffer.from(aSource + "!!"));
  expect(await fs.readFile(bPath)).toEqual(Buffer.from(bSource + "B"));
  expect(a.diskText).toBe(aSource + "!!");
  expect(b.diskText).toBe(bSource + "B");
  expect(a.revisionId).toBe(2);
  expect(b.revisionId).toBe(1);
  expect(a.lineEndings).toEqual({ lf: 1, crlf: 1, cr: 1, bom: true, dominant: "\n" });
});

test("a queued stale save cannot write after a newer edit", async () => {
  const dir = await directory(), file = path.join(dir, "note.md");
  await fs.writeFile(file, "disk");
  const doc = registry().create(file, "disk");
  doc.edit("old", makeRevisionId(1));
  const gate = deferred<void>();
  const blocker = doc.saves.run(() => gate.promise);
  const old = doc.save(file, doc.revisionId);
  doc.edit("new", makeRevisionId(2));
  const latest = doc.save(file, doc.revisionId);
  gate.resolve();
  await blocker;
  expect(await old).toBeNull();
  expect(await latest).not.toBeNull();
  expect(await fs.readFile(file, "utf8")).toBe("new");
});

test("a disk conflict or read-only reason in one session does not block another save", async () => {
  const dir = await directory();
  const aPath = path.join(dir, "a.md"), bPath = path.join(dir, "b.md");
  await Promise.all([fs.writeFile(aPath, "A"), fs.writeFile(bPath, "B")]);
  const docs = registry(), a = docs.create(aPath, "A"), b = docs.create(bPath, "B");
  a.edit("mine", makeRevisionId(1)); b.edit("saved B", makeRevisionId(1));
  await fs.writeFile(aPath, "external A");
  expect(await a.save(aPath, a.revisionId)).toBeNull();
  expect(a.conflict).toBe(true);
  expect(await b.save(bPath, b.revisionId)).not.toBeNull();
  expect(b.conflict).toBe(false);
  expect(await fs.readFile(aPath, "utf8")).toBe("external A");
  expect(await fs.readFile(bPath, "utf8")).toBe("saved B");
  const locked = docs.create(aPath, "external A", "edit", ENCODING_NOTICE);
  expect(locked.encoding).toBe("unsupported");
  expect(await locked.save(path.join(dir, "copy.md"), locked.revisionId, true)).toBeNull();
});

test("clean accepted rewrites retain the first unseen baseline until Mark Seen", async () => {
  const dir = await directory(), file = path.join(dir, "watch.md");
  await fs.writeFile(file, "First");
  const doc = registry().create(file, "First");
  await fs.writeFile(file, "Second");
  expect(await doc.acceptDisk("Second", true)).toBe(true);
  expect(doc.baseline).toEqual({ kind: "watch", text: "First" });
  doc.edit("Second", makeRevisionId(1));
  await fs.writeFile(file, "Third");
  expect(await doc.acceptDisk("Third", true)).toBe(true);
  expect(doc.baseline?.text).toBe("First");
  doc.edit("Third", makeRevisionId(2));
  doc.markSeen();
  expect(doc.baseline).toBeNull();
  await fs.writeFile(file, "Fourth");
  expect(await doc.acceptDisk("Fourth", true)).toBe(true);
  expect(doc.baseline?.text).toBe("Third");
  doc.dispose();
  expect(doc.baseline).toBeNull();
});

test("dirty and explicit conflict reloads do not start watch highlights", async () => {
  const dir = await directory(), file = path.join(dir, "conflict.md");
  await fs.writeFile(file, "Before");
  const doc = registry().create(file, "Before");
  doc.edit("Mine", makeRevisionId(1));
  await fs.writeFile(file, "Theirs");
  expect(await doc.acceptDisk("Theirs", true)).toBe(true);
  expect(doc.baseline).toBeNull();
  doc.setHeadBaseline("Committed");
  expect(doc.baseline).toEqual({ kind: "head", text: "Committed" });
  doc.markSeen();
  expect(doc.baseline).toBeNull();
});

test("reading the same HEAD text again keeps the baseline and its generation", async () => {
  const dir = await directory(), file = path.join(dir, "note.md");
  await fs.writeFile(file, "Current");
  const doc = registry().create(file, "Current");
  doc.setHeadBaseline("Committed");
  const baseline = doc.baseline, generation = doc.baselineGeneration;
  doc.setHeadBaseline("Committed");
  expect(doc.baseline).toBe(baseline);
  expect(doc.baselineGeneration).toBe(generation);
  doc.setHeadBaseline("Committed again");
  expect(doc.baseline).toEqual({ kind: "head", text: "Committed again" });
  expect(doc.baselineGeneration).toBe(generation + 1);
  // A watch baseline with the same text is still replaced by the commit baseline.
  doc.markSeen();
  doc.baseline = { kind: "watch", text: "Committed again" };
  const watched = doc.baselineGeneration;
  doc.setHeadBaseline("Committed again");
  expect(doc.baseline).toEqual({ kind: "head", text: "Committed again" });
  expect(doc.baselineGeneration).toBe(watched + 1);
});

test("Save As clears the baseline associated with the previous file", async () => {
  const dir = await directory(), file = path.join(dir, "old.md");
  await fs.writeFile(file, "Current");
  const doc = registry().create(file, "Current");
  doc.setHeadBaseline("Committed");
  doc.gitStatus = { available: true, active: true };
  expect(await doc.save(path.join(dir, "new.md"), doc.revisionId)).not.toBeNull();
  expect(doc.baseline).toBeNull();
  expect(doc.gitStatus).toEqual({ available: true, active: false });
});

test("a read-opened file prompts on immediate close, and explicit save releases the session guard", async () => {
  const { settleDocument } = await import("../src/main/lifecycle");
  const dir = await directory(), file = path.join(dir, "read-first.md");
  await fs.writeFile(file, "Original\r\n");
  const doc = registry().create(file, "Original\r\n", "read");
  let prompts = 0;
  const close = () => settleDocument({
    documentId: doc.documentId, autosave: () => doc.firstAutosave.allowed, hasPath: true,
    flush: async () => ({ documentId: doc.documentId, revisionId: doc.revisionId, dirty: doc.dirty, conflict: doc.conflict, text: doc.text }),
    save: async () => !!await doc.save(file, doc.revisionId),
    choose: async () => { prompts++; return "cancel"; },
  });
  // The edit may arrive only with the close flush. Eligibility is read after it.
  doc.edit("xOriginal\r\n", makeRevisionId(1));
  expect(await close()).toBe(false); expect(prompts).toBe(1);
  expect(await fs.readFile(file, "utf8")).toBe("Original\r\n");
  expect(await doc.save(file, doc.revisionId)).not.toBeNull();
  doc.edit("xyOriginal\r\n", makeRevisionId(2));
  expect(await close()).toBe(true); expect(prompts).toBe(1);
  expect(await fs.readFile(file, "utf8")).toBe("xyOriginal\r\n");
});

test("explicit reading actions keep normal autosave", async () => {
  const dir = await directory(), file = path.join(dir, "tasks.md");
  const source = "- [ ] Review\n"; await fs.writeFile(file, source);
  const doc = registry().create(file, source, "read");
  doc.edit("- [x] Review\n", makeRevisionId(1), true);
  expect(doc.firstAutosave.allowed).toBe(true);
  expect(await doc.save(file, doc.revisionId)).not.toBeNull();
  expect(await fs.readFile(file, "utf8")).toBe("- [x] Review\n");
});

for (const obstruction of ["missing parent", "directory"] as const) test(`Recreate reports ${obstruction} instead of silently cancelling close`, async () => {
  const dir = await directory(), folder = path.join(dir, "notes"), file = path.join(folder, "note.md");
  await fs.mkdir(folder); await fs.writeFile(file, "saved");
  const doc = registry().create(file, "saved");
  doc.edit("\uFEFFunsaved\r\nlast", makeRevisionId(1)); doc.unavailableReason = "The file is missing."; doc.conflict = true;
  await fs.unlink(file);
  if (obstruction === "missing parent") await fs.rmdir(folder);
  else await fs.mkdir(file);
  await expect(doc.save(file, doc.revisionId, false, true)).rejects.toThrow();
  expect(doc.text).toBe("\uFEFFunsaved\r\nlast"); expect(doc.dirty).toBe(true);
});

test("a document edited after settlement explains why Rename cannot proceed", async () => {
  const dir = await directory(), file = path.join(dir, "old.md"), target = path.join(dir, "new.md");
  await fs.writeFile(file, "saved");
  const doc = registry().create(file, "saved"); doc.edit("new edit", makeRevisionId(1));
  await expect(doc.move(target)).rejects.toThrow("The document changed. Save it and try again.");
  expect(await fs.readFile(file, "utf8")).toBe("saved");
  expect(await fs.stat(target).catch(() => null)).toBeNull();
  expect(doc.text).toBe("new edit");
});


test("a large save can finish after the small-save deadline", async () => {
  const deadlines = await import("../src/main/document-deadline");
  const file = path.join(await directory(), "large.md");
  const doc = registry().create(null, "");
  const text = "é".repeat(512 * 1024);
  doc.edit(text, makeRevisionId(1));
  const abort = new AbortController();
  const write = deferred<void>();
  const pending = write.promise.then(() => doc.save(file, doc.revisionId, true, false, abort.signal));
  const schedule = globalThis.setTimeout;
  const back = spyOn(globalThis, "setTimeout").mockImplementation(((callback: () => void, delay?: number) =>
    delay === 10_000 ? schedule(() => { callback(); write.resolve(); }, 0) : schedule(callback, delay)) as typeof setTimeout);
  const save = deadlines.documentDeadline(pending, abort, deadlines.saveDeadlineMs(text));
  back.mockRestore();
  schedule(write.resolve, 5);
  try {
    expect((await save)?.path).toBe(file);
    expect(await fs.readFile(file, "utf8")).toBe(text);
  } finally { await pending.catch(() => {}); }
});

test("a stalled save keeps other documents usable and cannot publish after its deadline", async () => {
  const { documentDeadline } = await import("../src/main/document-deadline");
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "smd-save-timeout-"));
  const slow = path.join(dir, "slow.md"), other = path.join(dir, "other.md");
  const registry = new DocumentRegistry();
  try {
    await fs.writeFile(slow, "old");
    const a = registry.create(slow, "old"), b = registry.create(null, "");
    a.edit("latest", makeRevisionId(1));
    b.edit("separate", makeRevisionId(1));
    let release!: () => void;
    const gate = new Promise<void>(resolve => { release = resolve; });
    const lstat = fs.lstat.bind(fs);
    const hook = spyOn(fs, "lstat").mockImplementation(async (...args) => {
      if (String(args[0]) === slow) await gate;
      return lstat(...args);
    });
    const abort = new AbortController();
    const pending = a.save(slow, a.revisionId, false, false, abort.signal);
    try {
      await expect(documentDeadline(pending, abort, 30)).rejects.toThrow("taking too long");
      expect(a.text).toBe("latest");
      expect((await b.save(other, b.revisionId, true))?.text).toBe("separate");
      release();
      await expect(pending).rejects.toThrow("taking too long");
      expect(await fs.readFile(slow, "utf8")).toBe("old");
    } finally { release(); hook.mockRestore(); }
  } finally { registry.dispose(); await fs.rm(dir, { recursive: true, force: true }); }
});

test("a renderer crash between disk acceptance and reload preserves the original conflict", async () => {
  const file = path.join(await directory(), "note.md");
  await fs.writeFile(file, "saved");
  const doc = registry().create(file, "saved");
  const incoming = "external";
  doc.edit("typed", makeRevisionId(1));
  await fs.writeFile(file, incoming);
  expect(await doc.acceptDisk(incoming, false, doc.revisionId)).toBe(true);
  expect(doc.interruptReload()).toBe(true);
  expect(doc.text).toBe("typed");
  expect(doc.diskText).toBe("saved");
  expect(doc.diskChange).toMatchObject({ kind: "text", text: incoming });
  expect(await doc.save(file, doc.revisionId)).toBeNull();
  expect(await fs.readFile(file, "utf8")).toBe(incoming);
});

test("review lock refuses unsaved edits, blocks edits and forced saves, and still accepts disk changes", async () => {
  const dir = await directory();
  const file = path.join(dir, "review.md"), copy = path.join(dir, "copy.md");
  const original = "- [ ] Review\n";
  await fs.writeFile(file, original);
  const docs = registry(), doc = docs.create(file, original);
  const r1 = makeRevisionId(1), r2 = makeRevisionId(2), r3 = makeRevisionId(3);
  expect(doc.edit("draft", r1)).toBe(true);
  expect(doc.setReviewLocked(true)).toBe(false);
  expect(doc.text).toBe("draft");
  expect(doc.edit(original, r2)).toBe(true);
  expect(doc.setReviewLocked(true)).toBe(true);
  expect(doc.canAutosave).toBe(false);
  expect(doc.edit(original, r2)).toBe(true);
  expect(doc.edit(original, r3)).toBe(false);
  expect(doc.edit("- [x] Review\n", r3)).toBe(false);
  expect(doc.editDelta({ baseRevision: r2, baseLength: original.length, changes: [{ from: 3, to: 4, insert: "x" }] }, r3)).toBe(false);
  expect(await doc.save(file, r2)).toBeNull();
  expect(await doc.save(copy, r2, true)).toBeNull();
  expect(await fs.readFile(file, "utf8")).toBe(original);
  expect(await fs.stat(copy).catch(() => null)).toBeNull();
  const external = "# Changed outside SimpleMD\n";
  await fs.writeFile(file, external);
  expect(await doc.acceptDisk(external, true, r2)).toBe(r3);
  expect(doc.text).toBe(external);
  expect(doc.reviewLocked).toBe(true);
  expect(doc.setReviewLocked(false)).toBe(true);
  expect(doc.edit("edited again", makeRevisionId(4))).toBe(true);
  docs.remove(doc.documentId);
  expect(docs.create(file, external).reviewLocked).toBe(false);
});

test("headChanges watches Git HEAD live, notifies onHeadChanged when baseline changes, and stops when disabled", async () => {
  const dir = await directory();
  const runGit = (...args: string[]) => execFileSync("git", args, { cwd: dir, stdio: "pipe" });
  runGit("init");
  runGit("config", "user.name", "Test");
  runGit("config", "user.email", "test@example.invalid");
  const file = path.join(dir, "note.md");
  await fs.writeFile(file, "First commit\n");
  runGit("add", ".");
  runGit("commit", "-m", "first");

  const doc = registry().create(file, "Working edit\n");
  let headChangesCount = 0;
  doc.onHeadChanged = () => { headChangesCount++; };

  expect(await doc.headChanges(true)).toEqual({ available: true, active: true });
  expect(doc.baseline).toEqual({ kind: "head", text: "First commit\n" });

  await fs.writeFile(file, "Second commit\n");
  runGit("add", ".");
  runGit("commit", "-m", "second");

  const deadline = Date.now() + 4000;
  while (Date.now() < deadline && headChangesCount === 0) await Bun.sleep(25);
  expect(headChangesCount).toBeGreaterThanOrEqual(1);
  expect(doc.baseline).toEqual({ kind: "head", text: "Second commit\n" });

  expect(await doc.headChanges(false)).toEqual({ available: true, active: false });
  expect(doc.baseline).toBeNull();
  const countAfterDisable = headChangesCount;
  await fs.writeFile(file, "Third commit\n");
  runGit("add", ".");
  runGit("commit", "-m", "third");
  await Bun.sleep(250);
  expect(headChangesCount).toBe(countAfterDisable);
});

test("finished --follow stream with non-empty text and dirty=true is crash-recoverable", () => {
  const doc = registry().create(null, "", "read");
  doc.stdinStreaming = true;
  const streamed = "\uFEFF# Streamed Output\r\nDone.\r\n";
  expect(doc.edit(streamed, makeRevisionId(1))).toBe(true);
  expect(doc.recoveryText).toBeUndefined();

  doc.stdinStreaming = false;
  doc.stdinBaseline = streamed;
  doc.dirty = true;
  expect(doc.recoveryText).toBe(streamed);

  // Empty finished stream is not checkpointed.
  const emptyDoc = registry().create(null, "", "read");
  emptyDoc.stdinStreaming = false;
  emptyDoc.stdinBaseline = "";
  emptyDoc.dirty = false;
  expect(emptyDoc.recoveryText).toBeUndefined();
});
