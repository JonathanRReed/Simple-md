import { expect, spyOn, test } from "bun:test";
import nodeFs from "node:fs";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import * as metadata from "../src/main/file-metadata";
import { DocumentRegistry } from "../src/main/document-registry";
import { duplicateDocumentFile } from "../src/main/file-actions";
import { moveNoReplace, renameNoReplace } from "../src/main/file-metadata";

const unsupported = async () => { throw Object.assign(new Error("Operation not supported"), { code: "NOEXCL" }); };
const noLink = async () => { throw Object.assign(new Error("Operation not supported"), { code: "ENOTSUP" }); };
for (const state of ["absent", "arrived", "link failure", "different volume"] as const) test(`publication with a hard-link fallback: ${state}`, async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-noexcl-"));
  const source = path.join(root, "source.md"), target = path.join(root, "target.md");
  const exact = "\uFEFF# note\r\nlast";
  try {
    await fs.writeFile(source, exact);
    if (state === "arrived") await fs.writeFile(target, "other file");
    const link = state === "link failure" || state === "different volume"
      ? async () => { throw Object.assign(new Error("link failed"), { code: state === "different volume" ? "EXDEV" : "EACCES" }); }
      : fs.link;
    const before = await fs.stat(source);
    const result = renameNoReplace(source, target, { exclusive: unsupported, link });
    if (state === "absent") {
      await result;
      expect(await fs.readFile(target, "utf8")).toBe(exact);
      expect(await fs.stat(source).catch(() => null)).toBeNull();
      const after = await fs.stat(target);
      expect({ mode: after.mode, mtime: Math.floor(after.mtimeMs), links: after.nlink, ino: after.ino }).toEqual({ mode: before.mode, mtime: Math.floor(before.mtimeMs), links: 1, ino: before.ino });
    } else {
      await expect(result).rejects.toMatchObject({ code: state === "arrived" ? "EEXIST" : state === "link failure" ? "EACCES" : "EXDEV" });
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

test("a hard link publishes draft saves, Save As, Recreate and Duplicate", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-noexcl-operations-"));
  const registry = new DocumentRegistry();
  const original = metadata.renameNoReplace;
  const rename = spyOn(metadata, "renameNoReplace").mockImplementation((source, target) => original(source, target, { exclusive: unsupported, link: fs.link }));
  const exact = "\uFEFFnote\r\nlast";
  try {
    const draft = registry.create(null, exact), first = path.join(root, "draft.md"), second = path.join(root, "save-as.md");
    expect(await draft.save(first, draft.revisionId)).not.toBeNull();
    expect(await draft.save(second, draft.revisionId, true)).not.toBeNull();
    await fs.unlink(second); draft.unavailableReason = "missing"; draft.conflict = true;
    expect(await draft.save(second, draft.revisionId, false, true)).not.toBeNull();
    const duplicate = path.join(root, "duplicate.md");
    await duplicateDocumentFile(duplicate, exact, { kind: "absent" });
    for (const file of [first, second, duplicate]) expect(await fs.readFile(file, "utf8")).toBe(exact);
  } finally { rename.mockRestore(); registry.dispose(); await fs.rm(root, { recursive: true, force: true }); }
});
test("a live move requires exclusive rename even when the volume supports hard links", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-noexcl-move-"));
  const source = path.join(root, "source.md"), target = path.join(root, "target.md");
  try {
    await fs.writeFile(source, "source");
    await expect(moveNoReplace(source, target, unsupported)).rejects.toMatchObject({ code: "ENOTSUP" });
    expect(await fs.readFile(source, "utf8")).toBe("source");
    expect(await fs.readdir(root)).toEqual(["source.md"]);
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});
test("a source replacement just before copy-tier removal is never unlinked", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-noexcl-source-race-"));
  const source = path.join(root, "source.md"), target = path.join(root, "target.md"), replacement = path.join(root, "replacement");
  const unlink = nodeFs.promises.unlink.bind(nodeFs.promises);
  const hook = spyOn(nodeFs.promises, "unlink").mockImplementation(async file => {
    if (String(file) === source) await fs.rename(replacement, source);
    await unlink(file);
  });
  try {
    await fs.writeFile(source, "source A");
    await fs.writeFile(replacement, "source B");
    const error = await renameNoReplace(source, target, { exclusive: unsupported, link: noLink }).catch(error => error);
    const contents = (file: string) => fs.readFile(file, "utf8").catch(() => null);
    expect([await contents(source), await contents(target), await contents(replacement)]).toEqual(["source A", null, "source B"]);
    expect(error?.code).toBe("ENOTSUP");
  } finally { hook.mockRestore(); await fs.rm(root, { recursive: true, force: true }); }
});
test("a failed sync never exposes a public inode or deletes an outside writer's append", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-noexcl-sync-race-"));
  const source = path.join(root, "source.md"), target = path.join(root, "target.md");
  const open = nodeFs.promises.open.bind(nodeFs.promises);
  let publicAtOpen: string | undefined;
  let outsideWrite = false;
  const hook = spyOn(nodeFs.promises, "open").mockImplementation(async (...args: Parameters<typeof open>) => {
    const handle = await open(...args);
    if (String(args[0]) !== target || args[1] !== "wx+") return handle;
    publicAtOpen = await fs.readFile(target, "utf8");
    handle.sync = async () => {
      await fs.appendFile(target, "outside writer");
      outsideWrite = true;
      throw Object.assign(new Error("injected sync failure"), { code: "EIO" });
    };
    return handle;
  });
  try {
    await fs.writeFile(source, "source");
    const error = await renameNoReplace(source, target, { exclusive: unsupported, link: noLink }).catch(error => error);
    expect({ publicAtOpen, outsideWrite, target: await fs.readFile(target, "utf8").catch(() => null) }).toEqual({ publicAtOpen: undefined, outsideWrite: false, target: null });
    expect(await fs.readFile(source, "utf8")).toBe("source");
    expect(error?.code).toBe("ENOTSUP");
  } finally { hook.mockRestore(); await fs.rm(root, { recursive: true, force: true }); }
});
test("a destination that appears first is never replaced, with or without hard links", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-noexcl-exists-"));
  const source = path.join(root, "source.md"), target = path.join(root, "target.md");
  try {
    await fs.writeFile(source, "source");
    for (const link of [fs.link, noLink]) for (const kind of ["file", "dangling link"] as const) {
      if (kind === "file") await fs.writeFile(target, "other writer"); else await fs.symlink(path.join(root, "nowhere"), target);
      await expect(renameNoReplace(source, target, { exclusive: unsupported, link })).rejects.toMatchObject({ code: link === noLink ? "ENOTSUP" : "EEXIST" });
      expect(kind === "file" ? await fs.readFile(target, "utf8") : await fs.readlink(target)).toBe(kind === "file" ? "other writer" : path.join(root, "nowhere"));
      expect(await fs.readFile(source, "utf8")).toBe("source");
      await fs.unlink(target);
    }
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});
test("unlink failure after hard-link publication preserves the destination and staging file", async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-noexcl-source-"));
  const source = path.join(root, "source.md"), target = path.join(root, "target.md");
  const unlink = nodeFs.promises.unlink.bind(nodeFs.promises);
  const hook = spyOn(nodeFs.promises, "unlink").mockImplementation(async file => {
    if (String(file) === source) {
      await fs.appendFile(target, " and outside writer");
      throw Object.assign(new Error("staging path is locked"), { code: "EPERM" });
    }
    await unlink(file);
  });
  try {
    await fs.writeFile(source, "source");
    await renameNoReplace(source, target, { exclusive: unsupported, link: fs.link });
    expect(await fs.readFile(source, "utf8")).toBe("source and outside writer");
    expect(await fs.readFile(target, "utf8")).toBe("source and outside writer");
  } finally { hook.mockRestore(); await fs.rm(root, { recursive: true, force: true }); }
});
