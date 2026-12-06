import { afterEach, expect, test } from "bun:test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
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
