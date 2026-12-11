import { afterEach, expect, spyOn, test } from "bun:test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { readDocument } from "../src/main/files";
import { DocumentRegistry } from "../src/main/document-registry";
import { makeRevisionId, type DiskChange } from "../src/shared/types";

const dirs: string[] = [], registries: DocumentRegistry[] = [];
afterEach(async () => {
  for (const registry of registries.splice(0)) registry.dispose();
  for (const dir of dirs.splice(0)) await fs.promises.rm(dir, { recursive: true, force: true });
});
async function fixture(text = "A", intent: "read" | "edit" = "edit") {
  const dir = await fs.promises.mkdtemp(path.join(fs.realpathSync(os.tmpdir()), "smd-watch-")); dirs.push(dir);
  const file = path.join(dir, "note.md"); await fs.promises.writeFile(file, text);
  const registry = new DocumentRegistry(); registries.push(registry);
  const doc = registry.create(file, text, intent), changes: DiskChange[] = [];
  doc.watch(change => changes.push(change));
  return { dir, file, doc, changes };
}
async function until(check: () => boolean, tries = 300) {
  for (let i = 0; i < tries; i++) { if (check()) return; await Bun.sleep(10); }
  expect(check()).toBe(true);
}
const texts = (changes: DiskChange[]) => changes.flatMap(change => change.kind === "text" ? [change.text] : []);

test("a change that is put back before it was accepted is reported, and the session recovers", async () => {
  const { file, doc, changes } = await fixture();
  await Bun.sleep(150);
  await fs.promises.writeFile(file, "B");
  await until(() => texts(changes).includes("B"));
  expect(doc.conflict).toBe(true);
  // Another program restores the original before the renderer accepted B.
  await fs.promises.writeFile(file, "A");
  await until(() => texts(changes).at(-1) === "A");
  expect(await doc.acceptDisk("A", true)).toBe(true);
  expect(doc.conflict).toBe(false);
  expect(doc.baseline).toBeNull();
  expect(doc.edit("A plus my edit", makeRevisionId(1))).toBe(true);
  expect(await doc.save(file, doc.revisionId)).not.toBeNull();
  expect(await fs.promises.readFile(file, "utf8")).toBe("A plus my edit");
  expect(doc.dirty).toBe(false);
});

test("accepting a change the disk no longer has hands the renderer the current text", async () => {
  const { file, doc, changes } = await fixture();
  doc.stopWatching();
  await fs.promises.writeFile(file, "C");
  expect(await doc.acceptDisk("B")).toBe(false);
  expect(changes).toEqual([{ kind: "text", text: "C", readOnlyReason: undefined, message: undefined }]);
  expect(doc.conflict).toBe(true);
  // The same stale request again adds nothing: the renderer already has C.
  expect(await doc.acceptDisk("B")).toBe(false);
  expect(changes).toHaveLength(1);
  expect(await doc.acceptDisk("C")).toBe(true);
  expect(doc.conflict).toBe(false);
  expect(doc.diskText).toBe("C");
});

test("a save whose directory sync outlasts the watcher is never reported as an external change", async () => {
  if (process.platform === "win32") return;
  const { dir, file, doc, changes } = await fixture("old");
  await Bun.sleep(150);
  const open = fs.promises.open.bind(fs.promises);
  let synced = false;
  // A slow volume: the file is already published while the directory sync is still running.
  const hook = spyOn(fs.promises, "open").mockImplementation((async (...args: Parameters<typeof open>) => {
    const handle = await open(...args);
    if (String(args[0]) === dir) {
      const sync = handle.sync.bind(handle);
      spyOn(handle, "sync").mockImplementationOnce(async () => { await Bun.sleep(400); synced = true; return sync(); });
    }
    return handle;
  }) as typeof fs.promises.open);
  try {
    expect(doc.edit("mine v1", makeRevisionId(1))).toBe(true);
    const saving = doc.save(file, doc.revisionId);
    // The user keeps typing while the save is still syncing.
    await Bun.sleep(200);
    expect(synced).toBe(false);
    expect(doc.conflict).toBe(false);
    expect(await saving).not.toBeNull();
    expect(synced).toBe(true);
    await Bun.sleep(300);
    expect(changes).toEqual([]);
    expect(doc.conflict).toBe(false);
    expect(doc.diskText).toBe("mine v1");
    // A real external change afterwards is still reported.
    await fs.promises.writeFile(file, "theirs");
    await until(() => texts(changes).includes("theirs"));
  } finally { hook.mockRestore(); }
});

test("a visible note follows the new inode immediately after saving", async () => {
  const { file, doc, changes } = await fixture();
  const followed: number[] = [];
  doc.watch(change => changes.push(change), () => ({
    close() {},
    follow(on) { if (on) { followed.push(fs.statSync(file).ino); } },
  }));
  await fs.promises.utimes(file, 1, 1);
  doc.follow(true);
  await doc.checked();
  const originalInode = (await fs.promises.stat(file)).ino;
  if (process.platform !== "win32") expect((await readDocument(file)).signature).toBeDefined();
  expect(doc.edit("saved", makeRevisionId(1))).toBe(true);
  expect(await doc.save(file, doc.revisionId)).not.toBeNull();
  await doc.checked();
  const newInode = (await fs.promises.stat(file)).ino;
  expect(newInode).not.toBe(originalInode);
  if (process.platform !== "win32") expect(doc.diskSignature).toBeDefined();
  expect(followed.at(-1)).toBe(newInode);
  expect(changes).toEqual([]);
});

test("a same-folder rename follows the file without making it dirty", async () => {
  const { dir, file, doc, changes } = await fixture();
  await doc.checked();
  const renamed = path.join(dir, "renamed.md");
  await fs.promises.rename(file, renamed);
  await until(() => doc.path === renamed, 100);
  expect(doc.dirty).toBe(false);
  expect(changes).toEqual([]);
});

test("a retargeted symlink follows changes in the new target's folder", async () => {
  if (process.platform === "win32") return;
  const { dir, file, doc, changes } = await fixture();
  const nested = path.join(dir, "nested");
  const other = path.join(nested, "other.md");
  const alias = path.join(dir, "alias.md");
  await fs.promises.mkdir(nested);
  await fs.promises.writeFile(other, "B");
  await fs.promises.symlink(file, alias);
  doc.logicalPath = alias;
  doc.watch(change => changes.push(change));
  await doc.checked();
  await fs.promises.symlink(other, alias + ".tmp");
  await fs.promises.rename(alias + ".tmp", alias);
  await until(() => texts(changes).includes("B"), 100);
  expect(doc.path).toBe(other);
  await fs.promises.writeFile(other, "C");
  await until(() => texts(changes).at(-1) === "C", 100);
});

test("a locked tab accepts an external atomic replacement without enabling source edits", async () => {
  const { dir, file, doc, changes } = await fixture("# Before\n", "read");
  expect(doc.setReviewLocked(true)).toBe(true);
  const replacement = path.join(dir, "replacement.md"), text = "# After\n";
  await fs.promises.writeFile(replacement, text);
  await fs.promises.rename(replacement, file);
  await until(() => texts(changes).includes(text));
  expect(await doc.acceptDisk(text, true, doc.revisionId)).toBe(makeRevisionId(1));
  expect(doc.text).toBe(text);
  expect(doc.reviewLocked).toBe(true);
  expect(doc.edit("new edit", makeRevisionId(2))).toBe(false);
  expect(await doc.save(file, doc.revisionId)).toBeNull();
  expect(await fs.promises.readFile(file, "utf8")).toBe(text);
});

test("concurrent auto-reload coalesces a newer external write arriving before smd:edit", async () => {
  const { file, doc } = await fixture("v1", "read");
  doc.stopWatching();
  await fs.promises.writeFile(file, "v2");
  expect(await doc.acceptDisk("v2", true, doc.revisionId)).toBe(true);
  expect(doc.diskText).toBe("v2");
  expect(doc.baseline).toEqual({ kind: "watch", text: "v1" });
  // Before renderer delivers smd:edit for v2, disk changes again to v3 and renderer accepts v3 at the same revision.
  await fs.promises.writeFile(file, "v3");
  expect(await doc.acceptDisk("v3", true, doc.revisionId)).toBe(true);
  expect(doc.diskText).toBe("v3");
  expect(doc.conflict).toBe(false);
  expect(doc.baseline).toEqual({ kind: "watch", text: "v1" });
  expect(doc.edit("v3", makeRevisionId(1))).toBe(true);
  expect(doc.dirty).toBe(false);
  expect(doc.text).toBe("v3");
  // Reverting back to the current buffer text mid-reload clears the pending reload cleanly.
  await fs.promises.writeFile(file, "v4");
  expect(await doc.acceptDisk("v4", true, doc.revisionId)).toBe(true);
  await fs.promises.writeFile(file, "v3");
  expect(await doc.acceptDisk("v3", true, doc.revisionId)).toBe(true);
  expect(doc.dirty).toBe(false);
  expect(doc.conflict).toBe(false);
  expect(doc.interruptReload()).toBe(false);
});

test("backup and dotfile rename targets do not hijack the open document", async () => {
  const { dir, file, doc } = await fixture("original", "read");
  await doc.checked();
  const backup = path.join(dir, "note.md.bak");
  await fs.promises.rename(file, backup);
  doc.revalidate();
  await doc.checked();
  expect(doc.path).toBe(file);
  expect(doc.unavailableReason).toBeDefined();
});

test("hidden dirty tab resets conflict when disk reverts to diskText", async () => {
  const { file, doc, changes } = await fixture("A", "edit");
  await doc.checked();
  expect(doc.edit("mine", makeRevisionId(1))).toBe(true);
  const past = new Date(Date.now() - 5000);
  await fs.promises.writeFile(file, "B");
  await fs.promises.utimes(file, past, past);
  doc.revalidate();
  await doc.checked();
  expect(doc.conflict).toBe(true);
  expect(texts(changes).at(-1)).toBe("B");
  await fs.promises.writeFile(file, "A");
  await fs.promises.utimes(file, new Date(Date.now() - 4000), new Date(Date.now() - 4000));
  doc.revalidate();
  await doc.checked();
  expect(doc.conflict).toBe(false);
  expect(await doc.save(file, doc.revisionId)).not.toBeNull();
  expect(await fs.promises.readFile(file, "utf8")).toBe("mine");
});

test("move resets baseline and gitStatus like Save As", async () => {
  const { dir, doc } = await fixture("body", "edit");
  doc.setHeadBaseline("committed");
  doc.gitStatus = { available: true, active: true };
  await doc.move(path.join(dir, "moved.md"));
  expect(doc.baseline).toBeNull();
  expect(doc.gitStatus).toEqual({ available: true, active: false });
});
