import { afterEach, expect, setDefaultTimeout, spyOn, test } from "bun:test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import * as metadata from "../src/main/file-metadata";
import { moveDocumentFile } from "../src/main/file-actions";
import { FileConflictError, writeAtomic } from "../src/main/files";
import { writeExportAtomic } from "../src/main/export-write";
import { siblingPath } from "../src/main/sibling-path";

setDefaultTimeout(60_000);
const dirs: string[] = [];
afterEach(async () => { for (const dir of dirs.splice(0)) await fs.promises.rm(dir, { recursive: true, force: true }); });
async function directory() {
  const dir = await fs.promises.mkdtemp(path.join(fs.realpathSync(os.tmpdir()), "smd-long-")); dirs.push(dir);
  return dir;
}
const bytes = (name: string) => Buffer.byteLength(name);
// A name may have 255 bytes on most volumes, and 255 UTF-16 units on APFS, HFS+ and NTFS, which is up to 765 bytes.
// The old temporary name added 42 characters to the document's own, so 214 was the first length that failed.
const names = {
  "214 ASCII bytes": "a".repeat(211) + ".md",
  "255 ASCII bytes": "a".repeat(252) + ".md",
  "255 bytes of two-byte letters": "\u00e9".repeat(126) + ".md",
  "255 bytes of four-byte characters": "\u{1F600}".repeat(63) + ".md",
  "255 two-byte letters": "\u00e9".repeat(252) + ".md",
  "255 three-byte letters": "\u6f22".repeat(252) + ".md",
  "255 units of four-byte characters": "\u{1F600}".repeat(126) + ".md",
};
/** Whether this volume takes the name at all. Volumes that count bytes refuse the longest multibyte names. */
async function allowed(dir: string, name: string): Promise<boolean> {
  try { await fs.promises.writeFile(path.join(dir, name), ""); await fs.promises.unlink(path.join(dir, name)); return true; }
  catch (error) { if (error instanceof Error && "code" in error && error.code === "ENAMETOOLONG") return false; throw error; }
}
const exact = "\ufefffirst\r\nuntouched\nlast", edited = "\ufeffsecond\r\nuntouched\nlast";
const unsupported = async () => { throw Object.assign(new Error("Operation not supported"), { code: "NOEXCL" }); };

test("a name beside a document always fits, keeps short names whole and never splits a character", () => {
  expect(path.basename(siblingPath("/notes/note.md", ".", ".1234.tmp"))).toBe(".note.md.1234.tmp");
  expect(path.basename(siblingPath("/notes/note.md", "", ".simplemd-conflict-1234"))).toBe("note.md.simplemd-conflict-1234");
  const after = ".00000000-0000-4000-8000-000000000000.tmp";
  for (const name of [...Object.values(names), "\u00e9".repeat(127) + "x", "a" + "\u{1F600}".repeat(63) + "bc", "e\u0301".repeat(127)]) {
    const made = path.basename(siblingPath(path.join("/notes", name), ".", after));
    expect(bytes(made)).toBeLessThanOrEqual(255);
    expect(made.startsWith(".") && made.endsWith(after)).toBe(true);
    const kept = made.slice(1, -after.length);
    expect(name.startsWith(kept)).toBe(true);
    expect(Buffer.from(kept, "utf8").toString("utf8")).toBe(kept);
    expect(kept.includes("\ufffd")).toBe(false);
    // As much of the name as fits is kept: one more character would not.
    const next = [...name.slice(kept.length)][0];
    if (next) expect(bytes(made) + bytes(next)).toBeGreaterThan(255);
  }
  const folder = path.resolve(path.sep, "notes", "deep");
  expect(path.dirname(siblingPath(path.join(folder, "note.md"), ".", ".tmp"))).toBe(folder);
});

for (const [label, name] of Object.entries(names)) for (const volume of ["exchange", "no exchange", "no exchange or exclusive rename"] as const) {
  test.skipIf(process.platform === "win32")(`a document named with ${label} is created and saved again (${volume})`, async () => {
    const dir = await directory(), file = path.join(dir, name);
    if (!await allowed(dir, name)) return;
    const hooks = volume === "exchange" ? [] : [spyOn(metadata, "exchangeFiles").mockImplementation(async () => ({ exchanged: false, metadataCopyFailed: false }))];
    const move = metadata.renameNoReplace;
    if (volume === "no exchange or exclusive rename") hooks.push(spyOn(metadata, "renameNoReplace").mockImplementation((source, target) => move(source, target, { exclusive: unsupported, link: fs.promises.link })) as never);
    try {
      // A new file is published without replacing anything, then saved over, then saved by a writer that lost a race.
      await writeAtomic(file, exact, null);
      expect(await fs.promises.readFile(file, "utf8")).toBe(exact);
      await writeAtomic(file, edited, exact);
      expect(await fs.promises.readFile(file, "utf8")).toBe(edited);
      await expect(writeAtomic(file, exact, exact)).rejects.toBeInstanceOf(FileConflictError);
      expect(await fs.promises.readFile(file, "utf8")).toBe(edited);
      expect(await fs.promises.readdir(dir)).toEqual([name]);
    } finally { for (const hook of hooks) hook.mockRestore(); }
  });
}

test.skipIf(process.platform === "win32")("a version kept for recovery beside a document with the longest name gets a name that fits", async () => {
  const dir = await directory();
  const name = await allowed(dir, names["255 two-byte letters"]) ? names["255 two-byte letters"] : names["255 bytes of two-byte letters"], file = path.join(dir, name);
  await fs.promises.writeFile(file, exact);
  const exchange = metadata.exchangeFiles;
  let calls = 0;
  const swap = spyOn(metadata, "exchangeFiles").mockImplementation(async (...args) => {
    // Another program replaces the file, the exchange displaces that version, and the helper's answer is lost (and rollback fails too).
    if (++calls === 1) {
      await fs.promises.writeFile(path.join(dir, "foreign"), "another program's version"); await fs.promises.rename(path.join(dir, "foreign"), file);
      await exchange(...args);
    }
    throw new Error("injected lost helper acknowledgement");
  });
  try {
    let conflict: unknown;
    try { await writeAtomic(file, edited, exact); } catch (error) { conflict = error; }
    if (!(conflict instanceof FileConflictError) || !conflict.recoveryPath) throw new Error("Missing recovery path");
    const kept = path.basename(conflict.recoveryPath);
    // The copy is visible, carries the start of the document's name and is not the hidden temporary file.
    expect(bytes(kept)).toBeLessThanOrEqual(255);
    expect(kept.startsWith("\u00e9".repeat(90)) && kept.includes(".simplemd-conflict-")).toBe(true);
    expect(await fs.promises.readFile(conflict.recoveryPath, "utf8")).toBe("another program's version");
    expect(await fs.promises.readFile(file, "utf8")).toBe(edited);
    expect((await fs.promises.readdir(dir)).sort()).toEqual([name, kept].sort());
  } finally { swap.mockRestore(); }
});

test.skipIf(process.platform === "win32")("moving and exporting to the longest available name work", async () => {
  const dir = await directory();
  const name = await allowed(dir, names["255 units of four-byte characters"]) ? names["255 units of four-byte characters"] : names["255 bytes of four-byte characters"];
  const source = path.join(dir, "source.md"), target = path.join(dir, name);
  await fs.promises.writeFile(source, exact); await fs.promises.writeFile(target, "previous destination");
  await expect(moveDocumentFile(source, target, exact)).rejects.toThrow("Choose an unused name.");
  expect(await fs.promises.readFile(source, "utf8")).toBe(exact);
  expect(await fs.promises.readFile(target, "utf8")).toBe("previous destination");
  await fs.promises.unlink(target);
  await moveDocumentFile(source, target, exact);
  expect(await fs.promises.readFile(target, "utf8")).toBe(exact);
  expect(await fs.promises.readdir(dir)).toEqual([name]);
  const exported = path.join(dir, names["255 ASCII bytes"]);
  await writeExportAtomic(exported, "exported", false);
  await writeExportAtomic(exported, "exported again", true);
  expect(await fs.promises.readFile(exported, "utf8")).toBe("exported again");
  expect((await fs.promises.readdir(dir)).sort()).toEqual([name, names["255 ASCII bytes"]].sort());
});
