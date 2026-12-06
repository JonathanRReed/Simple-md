import { afterEach, expect, spyOn, test } from "bun:test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileSignature, readDocument, readRegularFile, unchangedSince } from "../src/main/files";

const dirs: string[] = [];
afterEach(async () => { for (const dir of dirs.splice(0)) await fs.promises.rm(dir, { recursive: true, force: true }); });
async function fixture(bytes: Buffer | string) {
  const dir = await fs.promises.mkdtemp(path.join(os.tmpdir(), "smd-read-")); dirs.push(dir);
  const file = path.join(dir, "note.md"); await fs.promises.writeFile(file, bytes);
  return file;
}
async function countReads<T>(file: string, work: () => Promise<T>): Promise<{ result: T; reads: number; opens: number }> {
  const open = fs.promises.open.bind(fs.promises);
  let reads = 0, opens = 0;
  const hook = spyOn(fs.promises, "open").mockImplementation((async (...args: Parameters<typeof open>) => {
    const handle = await open(...args);
    if (String(args[0]) === file) {
      opens++;
      const read = handle.read.bind(handle);
      spyOn(handle, "read").mockImplementation(((...readArgs: Parameters<typeof read>) => { reads++; return read(...readArgs); }) as typeof handle.read);
    }
    return handle;
  }) as typeof fs.promises.open);
  try { return { result: await work(), reads, opens }; } finally { hook.mockRestore(); }
}

test("a large document is read with a constant number of requests and exact bytes", async () => {
  const bytes = Buffer.alloc(3 * 1024 * 1024 + 17);
  for (let i = 0; i < bytes.length; i++) bytes[i] = 32 + (i * 7) % 90;
  const file = await fixture(bytes);
  const { result, reads, opens } = await countReads(file, () => readRegularFile(file));
  expect(result.equals(bytes)).toBe(true);
  expect(opens).toBe(1);
  // One request for the bytes and one that finds the end, where the old loop needed one per 64 KB.
  expect(reads).toBeLessThanOrEqual(3);
  expect((await readRegularFile(await fixture(""))).length).toBe(0);
});

test("the read limit still applies before and during a read", async () => {
  const file = await fixture("x".repeat(100));
  await expect(readRegularFile(file, 99)).rejects.toThrow("read limit");
  expect((await readRegularFile(file, 100)).length).toBe(100);
});

test("a signature follows every kind of change and is withheld for coarse timestamps", async () => {
  const file = await fixture("one");
  const first = await readDocument(file);
  expect(first.text).toBe("one");
  if (first.signature === undefined) return; // This volume keeps whole-millisecond times: every check reads.
  expect(await unchangedSince(file, first.signature)).toBe(true);
  await Bun.sleep(5);
  await fs.promises.writeFile(file, "two");
  expect(await unchangedSince(file, first.signature)).toBe(false);
  const second = await readDocument(file);
  await Bun.sleep(5);
  await fs.promises.chmod(file, 0o600);
  await fs.promises.chmod(file, 0o644);
  expect(await unchangedSince(file, second.signature)).toBe(process.platform === "win32");
  const third = await readDocument(file);
  await fs.promises.writeFile(`${file}.swap`, "two"); await fs.promises.rename(`${file}.swap`, file);
  expect(await unchangedSince(file, third.signature)).toBe(false);
  await fs.promises.unlink(file);
  expect(await unchangedSince(file, third.signature)).toBe(false);
  expect(await unchangedSince(file, undefined)).toBe(false);
  const coarse = { dev: 1, ino: 2, size: 3, mtimeMs: 1_700_000_000_000, ctimeMs: 1_700_000_001_000 } as fs.Stats;
  expect(fileSignature(coarse)).toBeUndefined();
  expect(fileSignature({ ...coarse, mtimeMs: 1_700_000_000_000.25 } as fs.Stats)).toBe("1:2:3:1700000000000.25:1700000001000");
  expect(fileSignature(null)).toBeUndefined();
});

test("opening a document reads its file once: the refresh and the first watcher look use stat", async () => {
  const { DocumentRegistry } = await import("../src/main/document-registry");
  const file = await fixture("# Title\n\ntext\n");
  await Bun.sleep(30);
  const registry = new DocumentRegistry();
  try {
    // The same steps as an open: read, register, refresh before showing, then watch.
    const { result, opens } = await countReads(file, async () => {
      const first = await readDocument(file);
      const doc = registry.create(file, first.text, "read", first.readOnlyReason);
      doc.diskSignature = first.signature;
      const refreshed = await unchangedSince(file, doc.diskSignature);
      const changes: unknown[] = [];
      doc.watch(change => changes.push(change), () => ({ close() {}, follow() {} }));
      await doc.checked();
      return { signed: first.signature !== undefined, refreshed, changes };
    });
    if (!result.signed) return; // Whole-millisecond timestamps: every step reads, as before.
    expect(result.refreshed).toBe(true);
    expect(result.changes).toEqual([]);
    expect(opens).toBe(1);
  } finally { registry.dispose(); }
});
