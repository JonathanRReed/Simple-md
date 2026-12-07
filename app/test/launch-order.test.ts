import { expect, test } from "bun:test";
import fs from "node:fs";
import path from "node:path";
import { DocumentSession } from "../src/main/document-session";
import { decodeDocument, MAX_DOCUMENT_BYTES } from "../src/main/files";
import { FlushWaiters } from "../src/main/flush-waiters";
import { isDocumentText } from "../src/main/ipc-input";
import { settleDocument } from "../src/main/lifecycle";
import { isDocumentId, isRequestId, isRevisionId, makeDocumentId, makeRequestId } from "../src/shared/types";
import type { FlushResult } from "../src/shared/types";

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
  const offer = at("if (launchFiles[0]) prefetchLaunchFile(launchFiles[0]);");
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
  expect(main).toContain("if (host.dormant.has(doc.documentId) || cleanReadOnly) return resolve({");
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
  new Function("handle", "on", "context", "ipcSession", "payloadFor", "mainSender", "isDocumentId",
    new Bun.Transpiler({ loader: "ts" }).transformSync(wakeSource + mountSource))(
    register, register, () => host, () => doc, () => prepare, () => true, Number.isInteger,
  );
  const wake = handlers.get("smd:wake")!(doc.documentId);
  expect(host.dormant.has(doc.documentId)).toBe(true);
  deliver({ documentId: doc.documentId });
  await wake;
  expect(host.dormant.has(doc.documentId)).toBe(true);
  handlers.get("smd:pin-mounted")!(null, doc.documentId);
  expect(host.dormant.has(doc.documentId)).toBe(false);
});

test("close and quit can settle a clean invalid UTF-8 buffer above the IPC edit limit", async () => {
  const { text, readOnlyReason } = decodeDocument(Buffer.alloc(Math.floor(MAX_DOCUMENT_BYTES / 3) + 1, 0xff));
  expect(isDocumentText(text)).toBe(false);
  const doc = new DocumentSession(makeDocumentId(1), "/note.md", text, "read", readOnlyReason);
  const host = { dormant: new Set(), rendererReady: true, win: { isDestroyed: () => false, webContents: { id: 1 } } };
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
  expect(settled).toBe(true);
  expect(roundTrips).toBe(0);
});
