import type { RenderedBlocks } from "../../src/shared/render-core";
import type { Bridge } from "../../src/renderer/api";
import { DEFAULT_SETTINGS, makeDocumentId, makePaneId, makeRevisionId, type DocPayload, type DocumentId, type Settings } from "../../src/shared/types";
function assert(value: unknown, message: string): asserts value { if (!value) throw new Error(message); }
async function until(fn: () => boolean, message: string, tries = 400) {
  for (let i = 0; i < tries; i++) { if (fn()) return; await new Promise(resolve => setTimeout(resolve, 10)); }
  throw new Error(message);
}
export async function runBatch(input: { rendered: Record<string, RenderedBlocks>; html: string; css: string }) {
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  const style = document.createElement("style"); style.textContent = input.css; document.head.append(style);
  // about:blank cannot resolve the relative stylesheet, so no load event would ever come.
  new MutationObserver(records => {
    for (const record of records) for (const node of record.addedNodes)
      if (node instanceof HTMLLinkElement && node.getAttribute("href") === "katex.min.css") node.dispatchEvent(new Event("load"));
  }).observe(document.head, { childList: true });
  let onDoc: Parameters<Bridge["onDoc"]>[0] | undefined, onLayout: Parameters<Bridge["onLayout"]>[0] | undefined, onSettings: Parameters<Bridge["onSettings"]>[0] | undefined;
  const markers: string[] = [], ready = new Map<number, number>(), woken: number[] = [], mountedPins: number[] = [];
  let answerReady!: (value: { settings: Settings; platform: string; accent: string }) => void;
  let answerWake: ((payload: DocPayload) => void) | undefined;
  const saved: Settings = { ...DEFAULT_SETTINGS, autosave: false, mode: "split", uiMotion: "off" };
  Object.assign(window, { simplemd: {
    platform: "darwin",
    writingContext() {}, proseCounts: async () => ({ document: { words: 0, characters: 0 }, minutes: 1 }),
    menuCommands: async () => [], invokeMenu: async () => {},
    ready: () => new Promise(resolve => { answerReady = resolve; }),
    onContextMenu() {}, onNavigate() {}, onClosed() {}, onSaved() {}, onTransition() {}, onCommand() {}, onDiskChanged() {}, onFlushRequest() {},
    onSettings(cb: typeof onSettings) { onSettings = cb; }, onDoc(cb: typeof onDoc) { onDoc = cb; }, onLayout(cb: typeof onLayout) { onLayout = cb; },
    perfMarker(_id: number, marker: string) { markers.push(marker); }, documentReady(id: number) { ready.set(id, (ready.get(id) ?? 0) + 1); },
    paneMode() {}, releaseView() {}, editing() {}, setDirty() {}, edit() {}, setChromeVisible() {},
    markSeen: async () => true, gitStatus: async () => ({ available: true, active: false }),
    changes: async () => ({ kind: null, generation: 0, changes: { changed: [], deleted: [] } }),
    renderBlocks: async (text: string) => input.rendered[text.slice(2).trim()]!, mdxRanges: async () => ({ ranges: [] }), acceptDisk: async () => false,
    pinMounted: (id: number) => { mountedPins.push(id); },
    wake: (id: number) => new Promise<DocPayload>(resolve => { woken.push(id); answerWake = resolve; }),
  } });
  await import("../../src/renderer/app");
  await until(() => !!onDoc && !!onLayout && !!onSettings && !!answerReady, "App did not boot");
  const one = makeDocumentId(1), two = makeDocumentId(2), pin = makeDocumentId(3), pane0 = makePaneId(0);
  const payload = (id: DocumentId, name: string): DocPayload => ({ ...input.rendered[name]!, documentId: id, paneId: pane0, revisionId: makeRevisionId(0), path: `/tmp/${name}.md`, name: `${name}.md`, baseUrl: "file:///tmp/", text: `# ${name}\n`, intent: "read" });
  const heading = () => document.querySelector('.document-pane[data-active="true"] [data-element="doc"] h1')?.textContent ?? null;
  const show = async (tabs: DocumentId[], id: DocumentId) => {
    const before = ready.get(id) ?? 0;
    onLayout!({ tabs, panes: [{ paneId: pane0, documentId: id }], activePane: pane0, axis: "horizontal" });
    await until(() => (ready.get(id) ?? 0) > before, `Tab ${id} did not load`);
  };

  // Main sends a prepared launch document as soon as the window counts as loaded: settings, document and layout all arrive before the ready reply.
  onSettings!(saved);
  onDoc!(payload(one, "one"));
  await show([one], one);
  const modeBeforeReady = document.querySelector<HTMLElement>("#edit")!.dataset.mode;
  // The editor module is not asked for until the document is readable, and then only when the window is idle.
  const preloadBeforeReadable = markers.slice(0, markers.indexOf("first-readable") + 1).includes("editor-preload");
  assert(markers.includes("first-readable"), "The launch document never became readable");
  answerReady({ settings: saved, platform: "darwin", accent: "#0055aa" });
  await new Promise(resolve => setTimeout(resolve, 0));
  assert(heading() === "one", "The launch document is not on screen");

  // A restored pin is only a name in the tab strip. Nothing asks for its document until its tab is shown.
  onDoc!({ dormant: true, documentId: pin, paneId: pane0, revisionId: makeRevisionId(0), path: "/tmp/pin.md", name: "pin.md", baseUrl: "file:///tmp/", text: "", blocks: [], title: "pin.md", intent: "read" });
  onDoc!(payload(two, "two"));
  onLayout!({ tabs: [pin, one, two], pinned: [pin], panes: [{ paneId: pane0, documentId: one }], activePane: pane0, axis: "horizontal" });
  await until(() => document.querySelectorAll("#tabs .tab").length === 3, "The restored tab did not join the strip");
  const names = [...document.querySelectorAll<HTMLElement>("#tabs .tab")].map(tab => `${tab.title}:${tab.dataset.pinned}`);
  await show([pin, one, two], two);
  const askedBeforeShown = woken.length;

  // Showing the tab asks once. The document on screen stays until the restored one has come.
  onLayout!({ tabs: [pin, one, two], pinned: [pin], panes: [{ paneId: pane0, documentId: pin }], activePane: pane0, axis: "horizontal" });
  onLayout!({ tabs: [pin, one, two], pinned: [pin], panes: [{ paneId: pane0, documentId: pin }], activePane: pane0, axis: "horizontal" });
  await until(() => !!answerWake, "The restored tab did not ask for its document");
  const whileWaiting = heading();
  const asked = [...woken];
  onLayout!({ tabs: [pin, one, two], pinned: [pin], panes: [{ paneId: pane0, documentId: two }], activePane: pane0, axis: "horizontal" });
  answerWake!(payload(pin, "pin"));
  await new Promise(resolve => setTimeout(resolve, 0));
  assert(mountedPins.length === 0 && heading() === "two", "A hidden wake reply must not acknowledge a mount");
  onLayout!({ tabs: [pin, one, two], pinned: [pin], panes: [{ paneId: pane0, documentId: pin }], activePane: pane0, axis: "horizontal" });
  await until(() => (ready.get(pin) ?? 0) > 0, "The restored tab did not open");
  const afterWake = heading();
  // It is an ordinary tab from here on: leaving and returning asks nothing more.
  await show([pin, one, two], one);
  await show([pin, one, two], pin);
  const returned = heading();

  // Every split makes a pane and every return to one pane removes it. The KaTeX stylesheet is linked once.
  const pane1 = makePaneId(1), pane2 = makePaneId(2);
  const katexLinks = () => document.querySelectorAll('link[href="katex.min.css"]').length;
  const linksWithOnePane = katexLinks();
  const split = async (other: ReturnType<typeof makePaneId>) => {
    onLayout!({ tabs: [pin, one, two], pinned: [pin], panes: [{ paneId: pane0, documentId: pin }, { paneId: other, documentId: one }], activePane: pane0, axis: "horizontal" });
    await until(() => document.querySelectorAll(".document-pane").length === 2, "The second pane did not open");
    onLayout!({ tabs: [pin, one, two], pinned: [pin], panes: [{ paneId: pane0, documentId: pin }], activePane: pane0, axis: "horizontal" });
    await until(() => document.querySelectorAll(".document-pane").length === 1, "The second pane did not close");
  };
  await split(pane1); await split(pane2);
  await until(() => markers.includes("editor-ready"), "The editor module was never preloaded", 600);
  const preload = { beforeReadable: preloadBeforeReadable, afterReadable: markers.indexOf("editor-preload") > markers.indexOf("first-readable"), once: markers.filter(marker => marker === "editor-preload").length };
  return { modeBeforeReady, names, mountedPins, askedBeforeShown, whileWaiting, asked, afterWake, returned, askedAfterReturn: woken.length, linksWithOnePane, linksAfterSplits: katexLinks(), preload };
}
Object.assign(globalThis, { CorpusBrowser: { runBatch } });
