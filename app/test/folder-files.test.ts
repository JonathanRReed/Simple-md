import { afterAll, expect, test } from "bun:test";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { DocumentSession } from "../src/main/document-session";
import { watchDocument } from "../src/main/files";
import { FOLDER_LIMITS, invalidateFolderFiles, listFolderFiles, listFolderFilesDetailed } from "../src/main/folder-files";
import { parseConfig } from "../src/shared/config";
import { hasOtherFiles, stepFile, type FolderListing } from "../src/shared/folder-files";
import { makeDocumentId } from "../src/shared/types";

const root = await fs.mkdtemp(path.join(os.tmpdir(), "smd-folder-"));
afterAll(() => fs.rm(root, { recursive: true, force: true }));
async function folder(name: string, files: string[]): Promise<string> {
  const dir = path.join(root, name);
  await fs.mkdir(dir);
  await Promise.all(files.map(file => fs.writeFile(path.join(dir, file), "text\n")));
  return dir;
}
const names = (listing: FolderListing | null) => listing?.files.map(file => file.name);

test("a folder lists its own Markdown files in Finder order, without hidden files or subfolders", async () => {
  const dir = await folder("notes", ["note 10.md", "note 2.md", "Zebra.MDX", "apple.markdown", ".hidden.md", "image.png", "plain.txt", "LICENSE"]);
  await fs.mkdir(path.join(dir, "inner.md"));
  await fs.writeFile(path.join(dir, "inner.md", "deep.md"), "deep\n");
  const listing = await listFolderFiles(path.join(dir, "note 2.md"));
  expect(names(listing)).toEqual(["apple.markdown", "note 2.md", "note 10.md", "Zebra.MDX"]);
  expect(listing).toMatchObject({ folder: "notes", more: 0 });
  expect(listing!.files[0]!.path).toBe(path.join(dir, "apple.markdown"));
});

test.skipIf(process.platform === "win32")("a link to a file is listed under its own name", async () => {
  const dir = await folder("linked", ["AGENTS.md"]);
  await fs.symlink("AGENTS.md", path.join(dir, "CLAUDE.md"));
  expect(names(await listFolderFiles(path.join(dir, "AGENTS.md")))).toEqual(["AGENTS.md", "CLAUDE.md"]);
});

test("a folder that is gone is empty, and a very large one shows the files around the document", async () => {
  expect(names(await listFolderFiles(path.join(root, "gone", "a.md")))).toEqual([]);
  const total = FOLDER_LIMITS.files + 100;
  const dir = await folder("large", Array.from({ length: total }, (_, i) => `${i}.md`));
  const listing = (await listFolderFiles(path.join(dir, "250.md")))!;
  expect(listing.files).toHaveLength(FOLDER_LIMITS.files);
  expect(listing.more).toBe(100);
  expect(stepFile(listing, "250.md", 1)!.name).toBe("251.md");
  expect(stepFile(listing, "250.md", -1)!.name).toBe("249.md");
});

test("next and previous wrap, and start from where an unlisted file would be", () => {
  const listing = { folder: "docs", more: 0, files: ["a.md", "c.md"].map(name => ({ name, path: `/docs/${name}` })) };
  expect(stepFile(listing, "c.md", 1)!.name).toBe("a.md");
  expect(stepFile(listing, "A.md", -1)!.name).toBe("c.md");
  expect(stepFile(listing, "b.txt", 1)!.name).toBe("c.md");
  expect(stepFile(listing, "b.txt", -1)!.name).toBe("a.md");
  expect(hasOtherFiles({ ...listing, files: listing.files.slice(0, 1) }, "a.md")).toBe(false);
  // The ends of a cut list are not the ends of the folder.
  expect(stepFile({ ...listing, more: 5 }, "c.md", 1)).toBeUndefined();
});

test("no more than two folders are read at once, however quickly they are asked for", async () => {
  const finishes: ((names: string[]) => void)[] = [];
  const slow = { read: () => new Promise<string[]>(resolve => { finishes.push(resolve); }), deadline: 1000 };
  const all = ["one", "two", "three"].map(name => listFolderFiles(`/burst/${name}/a.md`, slow));
  expect(finishes).toHaveLength(2);
  for (const finish of finishes) finish(["a.md"]);
  expect((await Promise.all(all)).map(names)).toEqual([["a.md"], ["a.md"], undefined]);
});

test("an unreachable folder gives up, is not read again while it hangs, and cannot take every thread", async () => {
  let reads = 0;
  const hung: (() => void)[] = [];
  const read = () => new Promise<string[]>(resolve => { reads++; hung.push(() => resolve([])); });
  const slow = { read, deadline: 10 };
  expect(await listFolderFiles("/slow/one/a.md", slow)).toBeNull();
  expect(await listFolderFiles("/slow/one/b.md", slow)).toBeNull();
  expect(reads).toBe(1);
  expect(await listFolderFiles("/slow/two/a.md", slow)).toBeNull();
  expect(await listFolderFiles("/slow/three/a.md", slow)).toBeNull();
  expect(reads).toBe(2);
  for (const finish of hung) finish();
  await Bun.sleep(0);
  expect(names(await listFolderFiles("/slow/three/a.md", { read: async () => ["a.md"], deadline: 10 }))).toEqual(["a.md"]);
});

test("a slow read is shared whole, and a folder too big to read gives no partial list", async () => {
  let finish!: (names: string[]) => void;
  const slow = { read: () => new Promise<string[]>(resolve => { finish = resolve; }), deadline: 20 };
  expect(await listFolderFiles("/shared/slow/a.md", slow)).toBeNull();
  const second = listFolderFiles("/shared/slow/a.md", { ...slow, deadline: 1000 });
  finish(["a.md", "b.md"]);
  expect(names(await second)).toEqual(["a.md", "b.md"]);

  const limit = FOLDER_LIMITS.entries;
  FOLDER_LIMITS.entries = 2;
  try { expect(await listFolderFiles(path.join(await folder("too-big", ["1.md", "2.md", "3.md"]), "1.md"))).toBeNull(); }
  finally { FOLDER_LIMITS.entries = limit; }
});

test("a document's watcher reports files added and removed beside it, but not hidden ones", async () => {
  const dir = await folder("watched", ["a.md"]);
  const doc = new DocumentSession(makeDocumentId(1), path.join(dir, "a.md"), "text\n", "read");
  let renamed: ((file?: string) => void) | undefined;
  let changes = 0;
  doc.onFolderChanged = () => { changes++; };
  try {
    doc.watch(() => {}, (_file, _changed, _delay, options) => { renamed = options?.renamed; return { close() {}, follow() {} }; });
    renamed!(path.join(dir, ".a.md.1234.tmp"));
    renamed!(path.join(dir, "a.md"));
    renamed!(path.join(dir, "build.log"));
    expect(changes).toBe(0);
    // On a case-sensitive volume this is another file.
    renamed!(path.join(dir, "A.md"));
    renamed!(path.join(dir, "b.md"));
    renamed!(undefined);
    expect(changes).toBe(3);
    await doc.checked();
    // And the real watcher sends those events.
    doc.watch(() => {}, watchDocument);
    changes = 0;
    // The watcher arms on a timer, so a file written before then goes unseen. Keep adding until one is reported.
    for (let i = 0; i < 100 && !changes; i++) {
      await fs.writeFile(path.join(dir, `new${i}.md`), "new\n");
      await Bun.sleep(30);
    }
    expect(changes).toBeGreaterThan(0);
    await doc.checked();
  } finally { doc.dispose(); }
});

test("folder-files is on by default and the config turns it off", () => {
  expect(parseConfig("").settings).toMatchObject({ folderFiles: true, folderFilesCollapsed: false });
  expect(parseConfig("folder-files = off").settings.folderFiles).toBe(false);
});

test("invalidating a folder mid-scan triggers a fresh read instead of returning stale results", async () => {
  let firstFinish!: (names: string[]) => void;
  let calls = 0;
  const read = () => {
    calls++;
    if (calls === 1) return new Promise<string[]>(resolve => { firstFinish = resolve; });
    return Promise.resolve(["a.md", "b.md"]);
  };
  const first = listFolderFiles("/stale-mid-scan/a.md", { read, deadline: 1000 });
  invalidateFolderFiles("/stale-mid-scan");
  const second = listFolderFiles("/stale-mid-scan/a.md", { read, deadline: 1000 });
  firstFinish(["a.md"]);
  expect(names(await first)).toEqual(["a.md", "b.md"]);
  expect(names(await second)).toEqual(["a.md", "b.md"]);
  expect(calls).toBe(2);
});

test("listFolderFilesDetailed distinguishes ok, empty, too-large, timeout, and error results", async () => {
  const populated = await folder("detailed-ok", ["b.md", "a.md"]);
  const ok = await listFolderFilesDetailed(path.join(populated, "a.md"));
  expect(ok.kind).toBe("ok");
  if (ok.kind === "ok") {
    expect(ok.listing.folder).toBe("detailed-ok");
    expect(ok.listing.files.map(f => f.name)).toEqual(["a.md", "b.md"]);
  }

  const emptyDir = await folder("detailed-empty", ["notes.txt", ".hidden.md"]);
  expect(await listFolderFilesDetailed(path.join(emptyDir, "missing.md"))).toEqual({ kind: "empty" });
  expect(await listFolderFilesDetailed(path.join(root, "detailed-gone", "a.md"))).toEqual({ kind: "empty" });

  const limit = FOLDER_LIMITS.entries;
  FOLDER_LIMITS.entries = 2;
  try {
    const big = await folder("detailed-big", ["1.md", "2.md", "3.md"]);
    expect(await listFolderFilesDetailed(path.join(big, "1.md"))).toEqual({ kind: "too-large" });
  } finally {
    FOLDER_LIMITS.entries = limit;
  }

  let releaseSlow!: () => void;
  const slowRead = () => new Promise<string[]>(resolve => { releaseSlow = () => resolve([]); });
  expect(await listFolderFilesDetailed("/detailed-timeout/a.md", { read: slowRead, deadline: 15 })).toEqual({ kind: "timeout" });
  releaseSlow();
  await Bun.sleep(0);

  const failingRead = async () => { throw Object.assign(new Error("permission denied"), { code: "EACCES" }); };
  expect(await listFolderFilesDetailed("/detailed-error/a.md", { read: failingRead })).toEqual({ kind: "error" });
});
