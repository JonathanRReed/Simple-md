import { afterEach, expect, test } from "bun:test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { DocumentRegistry } from "../src/main/document-registry";
import type { DiskChange } from "../src/shared/types";

const dirs: string[] = [], registries: DocumentRegistry[] = [];
afterEach(async () => {
  for (const registry of registries.splice(0)) registry.dispose();
  for (const dir of dirs.splice(0)) await fs.promises.rm(dir, { recursive: true, force: true });
});
async function until(check: () => boolean, tries = 400) {
  for (let i = 0; i < tries; i++) { if (check()) return; await Bun.sleep(10); }
  expect(check()).toBe(true);
}
const texts = (changes: DiskChange[]) => changes.flatMap(change => change.kind === "text" ? [change.text] : []);

// A link or a command line can spell a name differently from the volume and still open the file.
for (const [label, stored, spelled] of [
  ["letter case", "README.md", "readme.md"],
  ["Unicode form", "café notes.md".normalize("NFD"), "café notes.md".normalize("NFC")],
] as const) test(`a document opened under another ${label} of its name still sees changes`, async () => {
  const dir = await fs.promises.mkdtemp(path.join(fs.realpathSync(os.tmpdir()), "smd-names-")); dirs.push(dir);
  const real = path.join(dir, stored); fs.writeFileSync(real, "a");
  const opened = path.join(dir, spelled);
  if (!fs.existsSync(opened)) return; // This volume tells the two names apart.
  const registry = new DocumentRegistry(); registries.push(registry);
  const doc = registry.create(opened, "a", "read"), changes: DiskChange[] = [];
  doc.watch(change => { changes.push(change); if (change.kind === "text") void doc.acceptDisk(change.text, true); });
  await Bun.sleep(200);
  fs.writeFileSync(`${real}.swap`, "b"); fs.renameSync(`${real}.swap`, real);
  await until(() => texts(changes).includes("b"));
  await Bun.sleep(200);
  fs.writeFileSync(real, "c");
  await until(() => texts(changes).at(-1) === "c");
  expect(new Set(texts(changes)).size).toBe(texts(changes).length);
});

test("events that carry the stored name reach a watcher opened under another spelling", async () => {
  const { spyOn } = await import("bun:test");
  const { watchDocument } = await import("../src/main/files");
  const listeners = new Map<string, (event: string, name: string | null) => void>();
  const watch = spyOn(fs, "watch").mockImplementation(((folder: string, listener: (event: string, name: string | null) => void) => {
    listeners.set(folder, listener);
    return { close() {}, on() { return this; } };
  }) as unknown as typeof fs.watch);
  // Node resolves links without correcting case or Unicode form. Only the native call returns the stored name.
  const native = fs.realpathSync.native;
  const resolved = spyOn(fs, "realpathSync").mockImplementation(((file: string) => file) as typeof fs.realpathSync);
  fs.realpathSync.native = ((file: string) => file.replace("readme.md", "README.md")) as typeof fs.realpathSync.native;
  const notes = path.resolve(path.sep, "notes"), drafts = path.resolve(path.sep, "drafts");
  let changes = 0;
  const watchers: { close(): void }[] = [];
  try {
    watchers.push(watchDocument(path.join(notes, "readme.md"), () => changes++, 1));
    listeners.get(notes)!("change", "README.md");
    await until(() => changes === 1);
    // A file that did not exist when the watch began has no stored name yet. Its events still match.
    fs.realpathSync.native = (() => { throw new Error("ENOENT"); }) as typeof fs.realpathSync.native;
    watchers.push(watchDocument(path.join(drafts, "café.md".normalize("NFC")), () => changes++, 1));
    listeners.get(drafts)!("rename", "Café.md".normalize("NFD"));
    await until(() => changes === 2);
    listeners.get(drafts)!("change", "other.md");
    await Bun.sleep(30);
    expect(changes).toBe(2);
  } finally {
    for (const watcher of watchers) watcher.close();
    fs.realpathSync.native = native; resolved.mockRestore(); watch.mockRestore();
  }
});
