import type { EditorView } from "@codemirror/view";
import type { RenderedBlocks } from "../../src/shared/render-core";
import type { Bridge } from "../../src/renderer/api";
import { settleDocument } from "../../src/main/lifecycle";
import { DEFAULT_SETTINGS, makeDocumentId, makePaneId, makeRequestId, makeRevisionId, type DocumentId, type FlushResult } from "../../src/shared/types";
function assert(value: unknown, message: string): asserts value { if (!value) throw new Error(message); }
async function until(fn: () => boolean, message: string) {
  for (let i = 0; i < 300; i++) { if (fn()) return; await new Promise(resolve => setTimeout(resolve, 10)); }
  throw new Error(message);
}
export async function runBatch(input: { text: string; incoming: string; rendered: RenderedBlocks; updated: RenderedBlocks; html: string; css: string }) {
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  const style = document.createElement("style"); style.textContent = input.css; document.head.append(style);
  let onDoc: Parameters<Bridge["onDoc"]>[0] | undefined, onLayout: Parameters<Bridge["onLayout"]>[0] | undefined;
  let onDiskChanged: Parameters<Bridge["onDiskChanged"]>[0] | undefined, onFlushRequest: Parameters<Bridge["onFlushRequest"]>[0] | undefined;
  let onCommand: Parameters<Bridge["onCommand"]>[0] | undefined;
  let onReviewLock: Parameters<NonNullable<Bridge["onReviewLock"]>>[0] | undefined;
  const ready = new Map<number, number>(), replies = new Map<number, FlushResult>(), disk = new Map<number, string>();
  let requests = 0;
  Object.assign(window, { simplemd: {
    writingContext() {}, proseCounts: async () => ({ document: { words: 0, characters: 0 }, minutes: 1 }),
    menuCommands: async () => [], invokeMenu: async () => {},
    ready: async () => ({ settings: { ...DEFAULT_SETTINGS, autosave: false, mode: "source", uiMotion: "off" }, platform: "darwin", accent: "#0055aa" }),
    onContextMenu() {}, onNavigate() {}, onClosed() {}, onSaved() {}, onTransition() {}, onSettings() {},
    onCommand(cb: typeof onCommand) { onCommand = cb; }, onDiskChanged(cb: typeof onDiskChanged) { onDiskChanged = cb; }, onFlushRequest(cb: typeof onFlushRequest) { onFlushRequest = cb; },
    onDoc(cb: typeof onDoc) { onDoc = cb; }, onLayout(cb: typeof onLayout) { onLayout = cb; },
    onReviewLock(cb: typeof onReviewLock) { onReviewLock = cb; },
    flushResponse(request: number, result: FlushResult) { replies.set(request, result); },
    perfMarker() {}, documentReady(id: number) { ready.set(id, (ready.get(id) ?? 0) + 1); }, paneMode() {}, releaseView() {}, editing() {}, setDirty() {}, edit() {},
    markSeen: async () => true, gitStatus: async () => ({ available: true, active: false }),
    changes: async () => ({ kind: null, generation: 0, changes: { changed: [], deleted: [] } }),
    renderBlocks: async (text: string) => text === input.incoming ? input.updated : input.rendered,
    mdxRanges: async () => ({ ranges: [] }),
    // Stands in for the main process: only the text the disk holds can be accepted.
    acceptDisk: async (text: string, id: number) => text === disk.get(id),
  } });
  await import("../../src/renderer/app");
  await until(() => !!onDoc && !!onLayout && !!onDiskChanged && !!onFlushRequest && !!onCommand, "App did not boot");
  const first = makeDocumentId(1), second = makeDocumentId(2), third = makeDocumentId(3), pane0 = makePaneId(0);
  const payload = (id: DocumentId, name: string) => ({ ...input.rendered, documentId: id, paneId: pane0, revisionId: makeRevisionId(0), path: `/tmp/${name}.md`, name: `${name}.md`, baseUrl: "file:///tmp/", text: input.text, intent: "read" as const });
  for (const [id, name] of [[first, "one"], [second, "two"], [third, "three"]] as const) { onDoc!(payload(id, name)); disk.set(id, input.text); }
  const tabs = [first, second, third];
  const show = async (id: DocumentId) => {
    const before = ready.get(id) ?? 0;
    onLayout!({ tabs, panes: [{ paneId: pane0, documentId: id }], activePane: pane0, axis: "horizontal" });
    await until(() => (ready.get(id) ?? 0) > before, `Tab ${id} did not load`);
  };
  const flush = async (id: DocumentId): Promise<FlushResult | null> => {
    const request = ++requests;
    onFlushRequest!(makeRequestId(request), id);
    await new Promise(resolve => setTimeout(resolve, 0));
    return replies.get(request) ?? null;
  };
  // Closing a tab, closing the window and quitting all ask main whether each document settles.
  const settles = (id: DocumentId) => settleDocument({ documentId: id, autosave: false, hasPath: true, flush: () => flush(id), save: async () => false, choose: async () => "cancel" });
  await show(first);
  // Leave unsaved edits in the second tab, then hide it too.
  await show(second);
  onCommand!("mode-source", second);
  await until(() => !!document.querySelector(".cm-content"), "Editor did not mount");
  const view = (document.querySelector(".cm-content") as HTMLElement & { cmTile: { root: { view: EditorView } } }).cmTile.root.view;
  view.dispatch({ changes: { from: view.state.doc.length, insert: "!" } });
  await show(third);
  assert((await flush(first))?.dirty === false && (await flush(second))?.dirty === true, "Hidden tabs report the wrong buffers");

  // Another program rewrites both hidden files.
  for (const id of [first, second]) { disk.set(id, input.incoming); onDiskChanged!({ kind: "text", text: input.incoming }, id); }
  const clean = await flush(first), dirty = await flush(second);
  assert(clean && !clean.conflict && !clean.dirty && clean.text === input.text, "A clean hidden tab holds a conflict");
  assert(await settles(first), "A clean hidden tab with an external change blocks close and quit");
  assert(await settles(third), "The visible tab does not settle");
  assert(dirty?.conflict && dirty.dirty && dirty.text === input.text + "!", "A hidden tab with unsaved edits lost its conflict protection");
  assert(!(await settles(second)), "A hidden tab with unsaved edits and an external change closed");

  // The clean tab takes the new text when it is shown, with no banner.
  await show(first);
  let shown: FlushResult | null = null;
  await until(() => { void flush(first).then(result => { shown = result; }); return shown?.text === input.incoming; }, "The clean tab did not take the new text");
  assert(shown && !(shown as FlushResult).conflict && !(shown as FlushResult).dirty, "The clean tab did not settle on the new text");
  assert(document.querySelector<HTMLElement>("#banner")!.hidden, "The clean tab showed a conflict banner");
  assert(await settles(first), "The clean tab does not close after taking the new text");

  // The edited tab still offers the choice when it is shown.
  await show(second);
  await until(() => !document.querySelector<HTMLElement>("#banner")!.hidden, "The edited tab did not offer the choice");
  assert([...document.querySelectorAll("#banner button")].some(button => button.textContent === "Keep mine"), "The edited tab lost its choices");
  assert((await flush(second))?.text === input.text + "!", "The edited tab lost its text");
  await show(third);
  onCommand!("mode-source", third);
  await until(() => !!document.querySelector(".cm-content"), "Review editor did not mount");
  onReviewLock!(third, true);
  await show(first);
  onDiskChanged!({ kind: "unavailable", message: "This file is missing." }, third);
  await show(third);
  const hasChoice = (label: string) => [...document.querySelectorAll("#banner button")].some(button => button.textContent === label);
  await until(() => hasChoice("Recreate file") && hasChoice("Save As…"), "A locked missing file lost its recovery actions");
  onDiskChanged!({ kind: "text", text: input.incoming, message: "Choose a version." }, third);
  assert(!hasChoice("Keep mine"), "A review lock offered to overwrite the disk version");
  onReviewLock!(third, false);
  await until(() => hasChoice("Keep mine") && document.querySelector(".cm-content")?.getAttribute("contenteditable") === "true",
    "Unlocking a remounted tab did not apply the pending conflict and restore editing");
  return { cleanCloses: true, dirtyProtected: true, takesNewText: true };
}
Object.assign(globalThis, { CorpusBrowser: { runBatch } });
