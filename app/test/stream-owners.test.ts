import { expect, test } from "bun:test";
import fs from "node:fs";
import path from "node:path";
import { StreamOwners, type StreamOwner } from "../src/main/stream-owners";

// Two windows as main sees them: each IPC event names the webContents that sent it.
const windowA = { id: 11 }, windowB = { id: 12 };
const owner = (sender: { id: number }, documentId: number, revisionId = 0): StreamOwner => ({ sender: sender.id, documentId, revisionId });

test("only the window, document and revision that opened a stream can continue it", () => {
  const owners = new StreamOwners();
  const token = owners.open(7, owner(windowA, 1, 3));
  expect(() => owners.claim(token, owner(windowB, 1, 3))).toThrow("belongs to another document");
  expect(() => owners.claim(token, owner(windowA, 2, 3))).toThrow("belongs to another document");
  expect(() => owners.claim(token)).toThrow("belongs to another document");
  // A refused claim changes nothing: the owner still continues the same worker stream.
  expect(owners.stream).toBe(7);
  expect(owners.claim(token, owner(windowA, 1, 3))).toBe(7);
  expect(owners.claim(token, owner(windowA, 1, 3))).toBe(7);
});

test("a stream ends for good when its document leaves the revision it was opened for", () => {
  const owners = new StreamOwners();
  const token = owners.open(1, owner(windowA, 1, 3));
  expect(owners.claim(token, owner(windowA, 1, 4))).toBeUndefined();
  expect(owners.stream).toBeUndefined();
  expect(owners.claim(token, owner(windowA, 1, 3))).toBeUndefined();
});

test("a stream number is never used twice, also after the worker starts counting again", () => {
  const owners = new StreamOwners();
  const first = owners.open(1, owner(windowA, 1));
  owners.reset();
  expect(owners.claim(first, owner(windowA, 1))).toBeUndefined();
  // The new worker calls its first stream 1 as well. The old number does not reach it.
  const second = owners.open(1, owner(windowB, 2));
  expect(second).not.toBe(first);
  expect(owners.claim(first, owner(windowA, 1))).toBeUndefined();
  expect(owners.claim(second, owner(windowB, 2))).toBe(1);
  // A newer stream replaces the live one, as it does in the worker.
  const third = owners.open(2, owner(windowA, 1));
  expect(owners.claim(second, owner(windowB, 2))).toBeUndefined();
  expect(owners.claim(third, owner(windowA, 1))).toBe(2);
});

test("closing or moving a document ends its stream and no other", () => {
  const owners = new StreamOwners();
  const token = owners.open(4, owner(windowA, 1));
  owners.release(2);
  expect(owners.claim(token, owner(windowA, 1))).toBe(4);
  owners.release(1);
  expect(owners.claim(token, owner(windowA, 1))).toBeUndefined();
  // The end of an older worker stream does not end the live one.
  const next = owners.open(5, owner(windowA, 3));
  owners.finish(4);
  expect(owners.claim(next, owner(windowA, 3))).toBe(5);
  owners.finish(5);
  expect(owners.claim(next, owner(windowA, 3))).toBeUndefined();
});

test("a stream opened without an owner is continued without one", () => {
  const owners = new StreamOwners();
  const token = owners.open(1);
  expect(() => owners.claim(token, owner(windowA, 1))).toThrow("belongs to another document");
  expect(owners.claim(token)).toBe(1);
});

test("a stream opened before its window exists waits for the window that adopts it", () => {
  const owners = new StreamOwners();
  // The launch document starts rendering before any window exists, so its stream has no owner yet.
  const token = owners.open(1);
  expect(owners.adopt(token + 1, owner(windowA, 1))).toBe(false);
  expect(owners.adopt(token, owner(windowA, 1, 2))).toBe(true);
  // From then on it is an ordinary owned stream: one owner, and no second adoption.
  expect(owners.adopt(token, owner(windowB, 1, 2))).toBe(false);
  expect(() => owners.claim(token, owner(windowB, 1, 2))).toThrow("belongs to another document");
  expect(() => owners.claim(token)).toThrow("belongs to another document");
  expect(owners.claim(token, owner(windowA, 1, 2))).toBe(1);
  // A stream that already has an owner is never handed to another one.
  const owned = owners.open(2, owner(windowA, 3));
  expect(owners.adopt(owned, owner(windowB, 3))).toBe(false);
  expect(owners.claim(owned, owner(windowA, 3))).toBe(2);
});

test("a prepared stream that no document took is abandoned, and a replaced one cannot be adopted", () => {
  const owners = new StreamOwners();
  const unused = owners.open(1);
  owners.abandon(unused + 1);
  expect(owners.stream).toBe(1);
  owners.abandon(unused);
  expect(owners.stream).toBeUndefined();
  expect(owners.adopt(unused, owner(windowA, 1))).toBe(false);
  // Another document started a stream first: the prepared one is gone and its open renders again.
  const prepared = owners.open(2);
  const other = owners.open(3, owner(windowB, 5));
  expect(owners.adopt(prepared, owner(windowA, 1))).toBe(false);
  owners.abandon(prepared);
  expect(owners.claim(other, owner(windowB, 5))).toBe(3);
});

test("main names the sending window, the document and its revision for every stream call", () => {
  const main = fs.readFileSync(path.resolve(import.meta.dir, "../src/main/main.ts"), "utf8");
  // The wrappers main imports require an owner, so the type check covers each call. These are the values it passes.
  expect(main).toMatch(/const sender = host\.win\.webContents\.id;\s*const owner = \(\) => \(\{ sender, documentId: doc\.documentId, revisionId: doc\.revisionId \}\);/);
  expect(main).toContain("return nextBlocks(stream, { sender: context().win.webContents.id, documentId: doc.documentId, revisionId: doc.revisionId });");
  expect(main.match(/startBlocks\(text, file, owner[,)]/g)).toHaveLength(2);
  expect(main.match(/startBlocks\(/g)).toHaveLength(2);
  // The one stream started with no owner is the launch document's, and its window adopts it before sending it on.
  expect(main.match(/, \(\) => undefined,/g)).toHaveLength(1);
  expect(main).toContain("return renderFromDisk(file, read.text, intent, () => undefined, read.stat);");
  expect(main).toContain("if (rendered && (rendered.stream === undefined || adoptStream(rendered.stream, owner()))) return rendered;");
  // A document that leaves the registry or moves to another window loses its stream.
  const removal = main.match(/new DocumentRegistry\(id => \{([\s\S]*?)\}, releaseRender\)/)?.[1];
  expect(removal).toContain("cliWaiters.closed(id);");
  expect(removal).toContain("releaseStream(id);");
  expect(removal).toContain("releaseDocumentDelta(id);");
  expect(main).toMatch(/origin\.layout\.remove\(doc\.documentId\);\r?\n\s*releaseStream\(doc\.documentId\);/);
});
