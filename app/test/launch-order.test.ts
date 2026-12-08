import { expect, test } from "bun:test";
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { DocumentSession } from "../src/main/document-session";
import { DocumentDeadlineError, documentDeadline } from "../src/main/document-deadline";
import { decodeDocument, MAX_DOCUMENT_BYTES } from "../src/main/files";
import { FlushWaiters } from "../src/main/flush-waiters";
import { ipcText, isDocumentText } from "../src/main/ipc-input";
import { settleDocument } from "../src/main/lifecycle";
import { isDocumentId, isRequestId, isRevisionId, makeDocumentId, makeRequestId, makeRevisionId } from "../src/shared/types";
import type { DiskChange, FlushResult } from "../src/shared/types";

const main = fs.readFileSync(path.resolve(import.meta.dir, "../src/main/main.ts"), "utf8");
const at = (text: string, from = 0) => {
  const index = main.indexOf(text, from);
  expect(index).toBeGreaterThanOrEqual(0);
  return index;
};

test("the renderer has the saved settings before a prepared document can reach it", () => {
  // Marking the window loaded lets a waiting document go out at once, ahead of the ready reply.
  const ready = at('handle("smd:ready"');
  const settings = at('sendTo(context(), "smd:settings", settings);', ready);
  const loaded = at("context().markLoaded();", ready);
  expect(settings).toBeLessThan(loaded);
  expect(loaded).toBeLessThan(at("return { settings, platform: process.platform, accent: systemAccent() };", ready));
});

test("the launch document is read and sent to the worker before the app waits to become ready", () => {
  // Everything up to app.whenReady() runs before the window exists. The offer reads and dispatches inside the call.
  const offer = at('if (launchOpens[0]?.kind === "file") prefetchLaunchFile(launchOpens[0].path);');
  expect(offer).toBeLessThan(at("void app.whenReady().then("));
  expect(at("if (!app.isReady() && !pendingOpens.size) prefetchLaunchFile(file);")).toBeLessThan(at("void app.whenReady().then("));
  // The render is started with the stat the read already holds, so nothing waits before the worker has it.
  expect(main).toContain("return renderFromDisk(file, read.text, intent, () => undefined, read.stat);");
  expect(main).toContain("const stat = known !== undefined ? known : await fs.promises.stat(file).catch(() => null);");
  // Both sides use the resolved file. CLI opens and in-place replacements leave the launch render alone.
  expect(main).toContain("launchPrefetch.offer(fs.realpathSync.native(file), launchIntent(file));");
  expect(main).toContain("const early = cli || replaced !== undefined ? undefined : launchPrefetch.take(canonical, intent);");
});

test("pinned files load beside the launch and never open ahead of the requested document", () => {
  // Pins start loading before the app is ready, each on its own.
  expect(at("pinRestore = { pins: new PinRestore(settings.pinnedPaths, loadPin), restored: [] };")).toBeLessThan(at("void app.whenReady().then("));
  const ready = at("void app.whenReady().then(");
  // Only a launch that asked for no document waits for the pins, to put the last one on screen.
  const guard = at("if (!pendingOpens.size) {", ready);
  const wait = at("await pinRestore.pins.settled;", guard);
  const requested = at("await pendingOpens.start();", ready);
  expect(wait).toBeLessThan(requested);
  expect(main.slice(guard, requested).match(/openCurrentFile\(/g)).toHaveLength(1);
  // The pins that were still loading are added after the requested documents have opened.
  expect(requested).toBeLessThan(at("await finishPinRestore(openedAtLaunch);", ready));
  // A restored tab is never rendered or sent as a document at launch. Its window asks when the tab is shown.
  const attach = main.slice(at("function attachRestoredPins("), at("async function finishPinRestore("));
  expect(attach).toContain("dormant: true");
  expect(attach).not.toMatch(/await |renderFromDisk|startBlocks|renderBlocks|payloadFor/);
});

test("the editor module is preloaded after the first readable paint, never at boot", () => {
  const app = fs.readFileSync(path.resolve(import.meta.dir, "../src/renderer/app.ts"), "utf8");
  // One import of the module, inside the preload, which only a readable document or a second of emptiness starts.
  expect(app.match(/import\("\.\/editor\.js"\)/g)).toHaveLength(1);
  expect(app).toContain("if (element?.dataset.firstReadable !== undefined) preloadEditor();");
  expect(app).toContain("requestIdleCallback(load, { timeout: 2000 })");
  expect(app).not.toMatch(/setTimeout\(\(\) => void import\("\.\/editor\.js"\), 0\)/);
});

test("a launch that names a document does not ask the system whether it is a login launch", () => {
  const ready = at("void app.whenReady().then(");
  const decision = at("const backgroundLaunch = !pendingOpens.size && (", ready);
  // The query sits behind the check for a named document, and the window is shown whenever one was named.
  expect(at("app.getLoginItemSettings().wasOpenedAtLogin));", decision)).toBeGreaterThan(decision);
  expect(main.match(/getLoginItemSettings\(\)\.wasOpenedAtLogin/g)).toHaveLength(1);
  expect(at("if (!backgroundLaunch) reveal();", decision)).toBeGreaterThan(decision);
});

test("the test driver is not part of the bundle an installed app starts with", () => {
  expect(main).not.toMatch(/^import .*driver\.js";$/m);
  expect(main).toContain('const { runDriver } = await import("./driver.js");');
});

test("main owns the flush while wake is pending or its payload has not mounted", async () => {
  const wakeSource = main.slice(at('  handle("smd:wake"'), at('  handle("smd:close-tab"'));
  const start = main.indexOf('  on("smd:pin-mounted"');
  const mountSource = start < 0 ? "" : main.slice(start, main.indexOf('  on("smd:document-ready"', start));
  const doc = { documentId: 7 };
  const host = { dormant: new Set([doc.documentId]), layout: { has: (id: number) => id === doc.documentId } };
  let deliver!: (payload: object) => void;
  const prepare = new Promise<object>(resolve => { deliver = resolve; });
  const handlers = new Map<string, (...args: unknown[]) => unknown>();
  const register = (channel: string, cb: (...args: unknown[]) => unknown) => { handlers.set(channel, cb); };
  new Function("handle", "on", "context", "ipcSession", "payloadFor", "mainSender", "isDocumentId", "registry",
    new Bun.Transpiler({ loader: "ts" }).transformSync(wakeSource + mountSource))(
    register, register, () => host, () => doc, () => prepare, () => true, Number.isInteger, new Map([[doc.documentId, doc]]),
  );
  const wake = handlers.get("smd:wake")!(doc.documentId);
  expect(host.dormant.has(doc.documentId)).toBe(true);
  deliver({ documentId: doc.documentId });
  await wake;
  expect(host.dormant.has(doc.documentId)).toBe(true);
  handlers.get("smd:pin-mounted")!(null, doc.documentId);
  expect(host.dormant.has(doc.documentId)).toBe(false);
});

async function settleWithoutRenderer(doc: DocumentSession, text: string, dormant = false) {
  const host = { dormant: new Set(dormant ? [doc.documentId] : []), rendererReady: true, win: { isDestroyed: () => false, webContents: { id: 1 } } };
  const flush = main.slice(at("const flushWaiters = "), at("/** Saves or discards"));
  const handler = main.slice(at('  on("smd:flush-response"'), at('  on("smd:dirty"'));
  let reply: (event: unknown, id: unknown, result: FlushResult) => void;
  let roundTrips = 0;
  const requestFlush = new Function("FlushWaiters", "makeRequestId", "sendTo", "on", "mainSender",
    "isRequestId", "isDocumentId", "isRevisionId", "isDocumentText", "setTimeout",
    new Bun.Transpiler({ loader: "ts" }).transformSync(flush + handler + "\nreturn requestFlush;"))(
    FlushWaiters, makeRequestId, (_host: unknown, _channel: string, id: unknown) => {
      roundTrips++;
      reply({ sender: host.win.webContents }, id, { text, documentId: doc.documentId, revisionId: doc.revisionId, dirty: false, conflict: false });
    },
    (_channel: string, callback: typeof reply) => { reply = callback; },
    () => true, isRequestId, isDocumentId, isRevisionId, isDocumentText,
    (callback: () => void) => setTimeout(callback, 0),
  ) as (doc: DocumentSession, host: object) => Promise<FlushResult | null>;
  const settled = await settleDocument({
    documentId: doc.documentId,
    autosave: false,
    hasPath: true,
    flush: () => requestFlush(doc, host),
    save: async () => { throw new Error("Cannot save a read-only buffer."); },
    choose: async () => { throw new Error("Clean buffers do not prompt."); },
  });
  return { settled, roundTrips };
}

test("closing a dormant pin uses its main-process buffer", async () => {
  const doc = new DocumentSession(makeDocumentId(1), "/note.md", "Pinned text", "read");
  expect(await settleWithoutRenderer(doc, doc.text, true)).toEqual({ settled: true, roundTrips: 0 });
});

test("close and quit can settle a clean invalid UTF-8 buffer above the IPC edit limit", async () => {
  const { text, readOnlyReason } = decodeDocument(Buffer.alloc(Math.floor(MAX_DOCUMENT_BYTES / 3) + 1, 0xff));
  expect(isDocumentText(text)).toBe(false);
  const doc = new DocumentSession(makeDocumentId(1), "/note.md", text, "read", readOnlyReason);
  expect(await settleWithoutRenderer(doc, text)).toEqual({ settled: true, roundTrips: 0 });
});

test("a watched rewrite above the edit limit is adopted in main and can settle", async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-watch-encoding-"));
  const file = path.join(dir, "note.md");
  const doc = new DocumentSession(makeDocumentId(1), file, "Original", "read");
  let change: DiskChange | undefined;
  try {
    fs.writeFileSync(file, doc.text);
    doc.watch(value => { change = value; }, () => ({ close() {}, follow() {} }));
    await doc.checked();
    fs.writeFileSync(file, Buffer.alloc(Math.floor(MAX_DOCUMENT_BYTES / 3) + 1, 0xff));
    fs.utimesSync(file, 1, 1);
    doc.revalidate();
    await doc.checked();
    if (change?.kind !== "text") throw new Error("Expected a disk text change.");
    expect(isDocumentText(change.text)).toBe(false);

    const deadline = main.slice(at("const stalledDocuments = "), at("async function saveText("));
    const source = main.slice(at('  handle("smd:accept-disk"'), at('  handle("smd:changes"'));
    let accept!: (...args: unknown[]) => Promise<boolean>;
    const recovered: boolean[] = [];
    new Function("handle", "ipcText", "ipcSession", "isRequestId", "isRevisionId", "documentDeadline", "DocumentDeadlineError", "updateRecovery",
      new Bun.Transpiler({ loader: "ts" }).transformSync(deadline + source))(
      (_channel: string, callback: typeof accept) => { accept = callback; },
      ipcText, () => doc, isRequestId, isRevisionId, documentDeadline, DocumentDeadlineError,
      (session: DocumentSession) => { recovered.push(session.text !== session.diskText); },
    );
    const changeId = change.changeId ?? change.text;
    const revision = makeRevisionId(1);
    const accepted = await accept(changeId, doc.documentId, true, makeRevisionId(0));
    expect(accepted).toBe(revision);
    expect(doc.revisionId).toBe(revision);
    expect(doc.text === change.text && doc.diskText === change.text).toBe(true);
    expect(recovered).toEqual([false]);
    expect(await settleWithoutRenderer(doc, change.text)).toEqual({ settled: true, roundTrips: 0 });
    expect(await accept(changeId, doc.documentId, true, makeRevisionId(0))).toBe(revision);
    expect(await accept(changeId, doc.documentId, true, makeRevisionId(2))).toBe(false);
  } finally {
    doc.dispose();
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("closing a pin while Wake waits for stat never queues a render after release", async () => {
  const disk = main.slice(at("async function renderFromDisk("), at("// The first document of a launch"));
  const payload = main.slice(at("async function payloadFor("), at("function updateTitle("));
  const wake = main.slice(at('  handle("smd:wake"'), at('  handle("smd:close-tab"'));
  const doc = new DocumentSession(makeDocumentId(1), "/note.md", "# Note", "read");
  const layout = new Set([doc.documentId]);
  const host = { dormant: new Set(layout), layout, mainPane: { paneId: 0 }, win: { webContents: { id: 1 } } };
  const registered = new Map([[doc.documentId, doc]]);
  let resumeStat!: (stat: object) => void;
  const stat = new Promise<object>(resolve => { resumeStat = resolve; });
  const events: string[] = [];
  let runWake!: (id: number) => Promise<object>;
  new Function("handle", "context", "ipcSession", "fs", "path", "isMdxDocument", "perfMark", "getCachedRender",
    "startBlocks", "setCachedRender", "registry", "abandonStream",
    new Bun.Transpiler({ loader: "ts" }).transformSync(disk + payload + wake))(
    (_channel: string, callback: typeof runWake) => { runWake = callback; }, () => host, () => doc,
    { promises: { stat: () => stat } }, path, () => false, () => {}, () => null,
    async () => { events.push("render"); return { title: "Note", blocks: [], stream: 1 }; },
    () => {}, registered, () => { events.push("abandon"); },
  );
  const pending = runWake(doc.documentId).catch(() => null);
  host.dormant.delete(doc.documentId);
  layout.delete(doc.documentId);
  registered.delete(doc.documentId);
  doc.dispose();
  events.push("release");
  resumeStat({ mtimeMs: 1, size: 6 });
  await pending;
  expect(events).toEqual(["release"]);
});
