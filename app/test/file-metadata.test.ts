import { expect, spyOn, test } from "bun:test";
import nodeFs from "node:fs";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import * as metadata from "../src/main/file-metadata";
import { DocumentRegistry } from "../src/main/document-registry";
import { duplicateDocumentFile, moveDocumentFile } from "../src/main/file-actions";
import { renameNoReplace } from "../src/main/file-metadata";

const unsupported = async () => { throw Object.assign(new Error("Operation not supported"), { code: "NOEXCL" }); };
const noLink = async () => { throw Object.assign(new Error("Operation not supported"), { code: "ENOTSUP" }); };
for (const links of [true, false]) for (const state of ["absent", "arrived", "link failure", "different volume"] as const) test(`unsupported exclusive rename preserves files ${links ? "with" : "without"} hard links: ${state}`, async () => {
  if (!links && (state === "link failure" || state === "different volume")) return;
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-noexcl-"));
  const source = path.join(root, "source.md"), target = path.join(root, "target.md");
  const exact = "\uFEFF# note\r\nlast";
  try {
    await fs.writeFile(source, exact);
    if (state === "arrived") await fs.writeFile(target, "other file");
    const link = !links ? noLink : state === "link failure" || state === "different volume"
      ? async () => { throw Object.assign(new Error("link failed"), { code: state === "different volume" ? "EXDEV" : "EACCES" }); }
      : fs.link;
    const before = await fs.stat(source);
    const result = renameNoReplace(source, target, { exclusive: unsupported, link });
    if (state === "absent") {
      await result;
      expect(await fs.readFile(target, "utf8")).toBe(exact);
      expect(await fs.stat(source).catch(() => null)).toBeNull();
      const after = await fs.stat(target);
      expect({ mode: after.mode, mtime: Math.floor(after.mtimeMs), links: after.nlink }).toEqual({ mode: before.mode, mtime: Math.floor(before.mtimeMs), links: 1 });
      // A hard link is the same file under its new name.
      if (links) expect(after.ino).toBe(before.ino);
    } else {
      await expect(result).rejects.toThrow();
      expect(await fs.readFile(source, "utf8")).toBe(exact);
      expect(await fs.readFile(target, "utf8").catch(() => null)).toBe(state === "arrived" ? "other file" : null);
    }
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});
test("exclusive rename errors other than unsupported never reserve a destination", async () => {
  let linked = false;
  await expect(renameNoReplace("unused", "unused", { exclusive: async () => { throw new Error("permission denied"); }, link: async () => { linked = true; } })).rejects.toThrow("permission denied");
  expect(linked).toBe(false);
});

for (const links of [true, false]) test(`unsupported rename supports draft saves, Save As, Recreate, Duplicate and Move ${links ? "with" : "without"} hard links`, async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-noexcl-operations-"));
  const registry = new DocumentRegistry();
  const original = metadata.renameNoReplace;
  const rename = spyOn(metadata, "renameNoReplace").mockImplementation((source, target) => original(source, target, { exclusive: unsupported, link: links ? fs.link : noLink }));
  const exact = "\uFEFFnote\r\nlast";
  try {
    const draft = registry.create(null, exact), first = path.join(root, "draft.md"), second = path.join(root, "save-as.md");
    expect(await draft.save(first, draft.revisionId)).not.toBeNull();
    expect(await draft.save(second, draft.revisionId, true)).not.toBeNull();
    await fs.unlink(second); draft.unavailableReason = "missing"; draft.conflict = true;
    expect(await draft.save(second, draft.revisionId, false, true)).not.toBeNull();
    const duplicate = path.join(root, "duplicate.md"), moved = path.join(root, "moved.md");
    await duplicateDocumentFile(duplicate, exact, { kind: "absent" });
    await moveDocumentFile(duplicate, moved, exact, { kind: "absent" });
    for (const file of [first, second, moved]) expect(await fs.readFile(file, "utf8")).toBe(exact);
  } finally { rename.mockRestore(); registry.dispose(); await fs.rm(root, { recursive: true, force: true }); }
});
/** Runs `meanwhile` after the bytes are written to a newly created destination and before they are checked. */
function duringWrite(target: string, meanwhile: () => Promise<void>) {
  const open = nodeFs.promises.open.bind(nodeFs.promises);
  return spyOn(nodeFs.promises, "open").mockImplementation((async (...args: Parameters<typeof open>) => {
    const handle = await open(...args);
    if (String(args[0]) !== target || args[1] !== "wx+") return handle;
    const sync = handle.sync.bind(handle);
    handle.sync = async () => { await meanwhile(); await sync(); };
    return handle;
  }) as typeof open);
}
for (const intrusion of ["takes the name", "writes into the new file"] as const) test(`without hard links, another writer that ${intrusion} keeps its bytes and the source stays`, async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-noexcl-race-"));
  const source = path.join(root, "source.md"), target = path.join(root, "target.md");
  const hook = duringWrite(target, async () => {
    if (intrusion === "takes the name") { await fs.writeFile(path.join(root, "other"), "other writer"); await fs.rename(path.join(root, "other"), target); }
    else await fs.appendFile(target, " and other writer");
  });
  try {
    await fs.writeFile(source, "source");
    await expect(renameNoReplace(source, target, { exclusive: unsupported, link: noLink })).rejects.toThrow("The destination changed while it was being written.");
    expect(await fs.readFile(target, "utf8")).toBe(intrusion === "takes the name" ? "other writer" : "source and other writer");
    expect(await fs.readFile(source, "utf8")).toBe("source");
  } finally { hook.mockRestore(); await fs.rm(root, { recursive: true, force: true }); }
});
test("a destination that appears first is never replaced, with or without hard links", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-noexcl-exists-"));
  const source = path.join(root, "source.md"), target = path.join(root, "target.md");
  try {
    await fs.writeFile(source, "source");
    for (const link of [fs.link, noLink]) for (const kind of ["file", "dangling link"] as const) {
      if (kind === "file") await fs.writeFile(target, "other writer"); else await fs.symlink(path.join(root, "nowhere"), target);
      await expect(renameNoReplace(source, target, { exclusive: unsupported, link })).rejects.toMatchObject({ code: "EEXIST" });
      expect(kind === "file" ? await fs.readFile(target, "utf8") : await fs.readlink(target)).toBe(kind === "file" ? "other writer" : path.join(root, "nowhere"));
      expect(await fs.readFile(source, "utf8")).toBe("source");
      await fs.unlink(target);
    }
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});
test("a source that cannot be removed leaves no second copy, and only regular files take the fallback", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-noexcl-source-"));
  const source = path.join(root, "source.md"), target = path.join(root, "target.md"), folder = path.join(root, "folder");
  try {
    await fs.writeFile(source, "source"); await fs.mkdir(folder);
    for (const link of [fs.link, noLink]) {
      const unlink = nodeFs.promises.unlink.bind(nodeFs.promises);
      const hook = spyOn(nodeFs.promises, "unlink").mockImplementation((async (file: Parameters<typeof unlink>[0]) => {
        if (String(file) === source) throw Object.assign(new Error("source is locked"), { code: "EPERM" });
        return unlink(file);
      }) as typeof unlink);
      try { await expect(renameNoReplace(source, target, { exclusive: unsupported, link })).rejects.toThrow("source is locked"); }
      finally { hook.mockRestore(); }
      expect(await fs.readFile(source, "utf8")).toBe("source");
      expect(await fs.lstat(target).catch(() => null)).toBeNull();
      await expect(renameNoReplace(folder, target, { exclusive: unsupported, link })).rejects.toMatchObject({ code: "ENOTSUP" });
      expect(await fs.lstat(target).catch(() => null)).toBeNull();
      expect((await fs.stat(folder)).isDirectory()).toBe(true);
    }
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});
