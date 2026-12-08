import { expect, test } from "bun:test";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { closeTabs, tabsToClose } from "../src/shared/closed-tabs";
import { makeDocumentId } from "../src/shared/types";
import { openArgs, OpenRequests, urlOpenRequest } from "../src/main/open-requests";
import { DocumentWaiters, parseCliRequest, parseOpenUrl } from "../src/main/cli-protocol";
import { cliOpenTarget, openCliBatch } from "../src/main/cli-open";
import { DocumentRegistry } from "../src/main/document-registry";
import fs from "node:fs/promises";
import os from "node:os";
const ids = [0, 1, 2, 3, 4].map(makeDocumentId);
test("group close protects pins, respects strip order and stops on cancellation", async () => {
  expect(tabsToClose(ids, [ids[3]!], ids[1]!, true)).toEqual([ids[2]!, ids[4]!]);
  expect(tabsToClose(ids, [ids[0]!, ids[3]!], ids[1]!, false)).toEqual([ids[2]!, ids[4]!]);
  expect(tabsToClose(ids, [], makeDocumentId(999), false)).toEqual([]);
  const closed: number[] = []; await closeTabs(ids, async id => { closed.push(id); return id !== ids[1]; }); expect(closed).toEqual([0, 1]);
});
const fileRequest = (path: string) => ({ kind: "file" as const, path });
const openUrl = (file: string, query: string) => `simplemd://open?path=${encodeURIComponent(path.resolve(file))}&${query}`;
test("argv opens mixed paths and local URLs in order, decoding file URLs once", () => {
  const local = path.resolve("/work", "Café 25% #.md");
  const url = openUrl("chapter.mdx", "heading=café");
  const args = ["app", "/app", "--background", "a.md", url, "directory.md", "COMMIT_EDITMSG", pathToFileURL(local).href,
    "file://remote/path.md", "file:///bad%2Fname.md", "image.png", "--", "-draft.md"];
  expect(openArgs(args, "/work", error => { throw error; }, file => !["app", "directory.md"].includes(path.basename(file)))).toEqual([
    fileRequest(path.resolve("/work", "a.md")), { kind: "url", path: path.resolve("chapter.mdx"), location: { kind: "heading", heading: "café" } },
    fileRequest(path.resolve("/work", "COMMIT_EDITMSG")), fileRequest(local), fileRequest(path.resolve("/work", "-draft.md")),
  ]);
});
test("native file requests preserve pre-ready events and events arriving during drain", async () => {
  const first = openUrl("a.md", "line=3"), second = openUrl("b.md", "heading=last");
  const seen: unknown[] = [], failures: unknown[] = [];
  const failed = (error: unknown) => { failures.push(error); };
  const queue = new OpenRequests(async request => {
    seen.push(request);
    if (request.path === path.resolve("a.md")) queue.add([fileRequest("c.md")]);
  });
  queue.add(openArgs(["app", first], process.cwd(), failed));
  queue.add(urlOpenRequest("simplemd://open", failed));
  queue.add(urlOpenRequest(second, failed));
  expect(seen).toEqual([]); expect(queue.size).toBe(2); expect(failures).toHaveLength(1);
  await queue.start();
  expect(seen).toEqual([
    { kind: "url", path: path.resolve("a.md"), location: { kind: "line", line: 3 } },
    { kind: "url", path: path.resolve("b.md"), location: { kind: "heading", heading: "last" } },
    fileRequest("c.md"),
  ]);
});
test("failed native open does not prevent subsequent files from opening", async () => {
  const seen: string[] = [], failures: unknown[] = [];
  const queue = new OpenRequests(async ({ path }) => { seen.push(path); if (path === "bad") throw new Error("missing"); }, error => { failures.push(error); });
  queue.add(["a", "bad", "b"].map(fileRequest)); await queue.start(); expect(seen).toEqual(["a", "bad", "b"]); expect(failures).toHaveLength(1);
});
test("CLI batch protocol validates each location, creation flag and request size", () => {
  const secret = "a".repeat(64), file = path.resolve("note.md");
  const request = { version: 1, id: "batch", secret, command: "open-many", wait: true, files: [{ path: file, line: 12, create: true }, { path: path.resolve("b.mdx"), heading: "hello", create: true }] };
  expect(parseCliRequest(request, secret, 200)).toMatchObject({ command: "open-many", wait: true, files: [{ path: file, location: { kind: "line", line: 12 }, create: true }, { location: { kind: "heading", heading: "hello" } }] });
  for (const files of [[], [{ path: "relative.md" }], [{ path: file, create: "yes" }], [{ path: file, line: 1, heading: "x" }]]) expect(() => parseCliRequest({ ...request, files }, secret, 200)).toThrow();
  expect(() => parseOpenUrl(`simplemd://open?path=${encodeURIComponent(file)}&create=true`)).toThrow();
});
test("CLI missing-file drafts write nothing, save to their bound path and reject an intervening file", async () => {
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "smd-drafts-")), file = path.join(dir, "new.mdx"), registry = new DocumentRegistry();
  try {
    await expect(cliOpenTarget(file, false)).rejects.toThrow();
    const target = await cliOpenTarget(file, true); expect(target.kind).toBe("draft");
    expect(await fs.readdir(dir)).toEqual([]);
    await expect(cliOpenTarget(path.join(dir, "missing/note.md"), true)).rejects.toThrow();
    await expect(cliOpenTarget(dir, true)).rejects.toThrow("regular files");
    const doc = registry.create(null, "draft\r\n"); doc.draftPath = target.path;
    await fs.writeFile(file, "arrived later");
    await expect(doc.save(target.path, doc.revisionId)).rejects.toThrow(); expect(doc.path).toBeNull(); expect(doc.text).toBe("draft\r\n"); expect(await fs.readFile(file, "utf8")).toBe("arrived later");
    await fs.unlink(file); expect((await doc.save(target.path, doc.revisionId))?.path).toBe(target.path); expect(await fs.readFile(file, "utf8")).toBe("draft\r\n"); expect(doc.draftPath).toBeUndefined();
  } finally { registry.dispose(); await fs.rm(dir, { recursive: true, force: true }); }
});

test("a CLI batch completes once after the final distinct tab closes, including duplicate targets", async () => {
  const waiters = new DocumentWaiters();
  const doc = makeDocumentId(1), draft = makeDocumentId(2);
  let completed = 0;
  const register = async (id: typeof doc, closed: () => void) => waiters.add(id, closed);
  const closed = () => { completed++; };
  await openCliBatch([doc, doc, draft, draft], register, closed);
  waiters.closed(doc);
  expect(completed).toBe(0);
  waiters.closed(draft);
  expect(completed).toBe(1);
  expect(waiters.size).toBe(0);

  const disconnect = await openCliBatch([doc, draft, doc], register, closed);
  disconnect();
  expect(waiters.size).toBe(0);
  await expect(openCliBatch([doc, null, draft], async (id, done) => {
    if (id === null) throw new Error("bad path");
    return register(id, done);
  }, closed)).rejects.toThrow("bad path");
  expect(waiters.size).toBe(0);
  waiters.closeAll();
  expect(completed).toBe(1);
});
test("a batch closed during acceptance still sends exactly one final close", async () => {
  let closed = 0;
  await openCliBatch(["a", "b"], async (_file, done) => { done(); return () => {}; }, () => { closed++; });
  expect(closed).toBe(1);
});

test("a bound draft can replace its destination only after an explicit Save As confirmation", async () => {
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "smd-confirmed-draft-")), registry = new DocumentRegistry();
  try {
    const file = path.join(dir, "draft.md"), doc = registry.create(null, "current buffer"); doc.draftPath = file;
    await fs.writeFile(file, "intervening file");
    await expect(doc.save(file, doc.revisionId)).rejects.toThrow();
    expect(await fs.readFile(file, "utf8")).toBe("intervening file");
    expect((await doc.save(file, doc.revisionId, true))?.path).toBe(file);
    expect(await fs.readFile(file, "utf8")).toBe("current buffer");
  } finally { registry.dispose(); await fs.rm(dir, { recursive: true, force: true }); }
});
