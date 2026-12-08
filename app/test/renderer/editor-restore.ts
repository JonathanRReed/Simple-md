import { EditorView } from "@codemirror/view";
import { foldedRanges } from "@codemirror/language";
import { getMdxRanges } from "../../src/renderer/mdx-syntax";
import { findMdxRanges } from "../../src/shared/mdx-ranges";
import { createPane } from "../../src/renderer/pane";
import { applyDocumentStyle } from "../../src/renderer/document-style";
import { DEFAULT_SETTINGS, makeDocumentId, makePaneId, makeRevisionId, type Settings } from "../../src/shared/types";
import type { RenderedBlocks } from "../../src/shared/render-core";

function assert(value: unknown, message: string): asserts value { if (!value) throw new Error(message); }
async function until(predicate: () => boolean, message: string) {
  for (let i = 0; i < 150; i++) { if (predicate()) return; await new Promise(resolve => setTimeout(resolve, 10)); }
  throw new Error(message);
}

export async function runBatch(input: { text: string; rendered: RenderedBlocks; html: string; css: string }) {
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  const style = document.createElement("style"); style.textContent = input.css; document.head.append(style);
  const settings: Settings = { ...DEFAULT_SETTINGS, autosave: false, outlineRail: false, uiMotion: "off" };
  applyDocumentStyle(settings);
  const template = document.querySelector<HTMLTemplateElement>("#pane-template")!;
  const root = template.content.firstElementChild!.cloneNode(true);
  assert(root instanceof HTMLElement, "Pane template missing");
  for (const element of root.querySelectorAll<HTMLElement>("[id]")) element.dataset.element = element.id;
  const stage = document.querySelector<HTMLElement>("#stage")!; stage.dataset.panes = "1"; stage.append(root);
  Object.assign(window, { simplemd: {
    writingContext() {}, proseCounts: async () => ({ document: { words: 0, characters: 0 }, minutes: 1 }),
    menuCommands: async () => [], invokeMenu: async () => {}, perfMarker() {},
    documentReady() {}, paneMode() {}, releaseView() {}, editing() {}, setDirty() {}, edit() {},
    changes: async () => ({ kind: null, generation: 0, changes: { changed: [], deleted: [] } }),
    renderBlocks: async () => input.rendered, renderFragment: async () => ({ html: "" }),
  } });
  const pane = createPane(root, makePaneId(0), { active: () => false, changed() {}, tabs: () => [] });
  pane.settings(settings);
  await pane.load({ ...input.rendered, documentId: makeDocumentId(1), paneId: makePaneId(0), revisionId: makeRevisionId(0), path: "/tmp/restore.md", name: "restore.md", baseUrl: "file:///tmp/", text: input.text, intent: "read" });

  // Reproduce the browser's microtask checkpoint between two rAF callbacks:
  // CodeMirror's first measure completes, the reader scrolls, then pane entry
  // gets its callback. Keep real layout and CodeMirror measurement underneath.
  const request = window.requestAnimationFrame.bind(window);
  const cancel = window.cancelAnimationFrame.bind(window);
  let next = 1_000_000;
  const frames = new Map<number, FrameRequestCallback>();
  window.requestAnimationFrame = callback => { const id = ++next; frames.set(id, callback); return id; };
  window.cancelAnimationFrame = id => { if (!frames.delete(id)) cancel(id); };
  async function frame(): Promise<void> {
    const time = await new Promise<number>(resolve => request(resolve));
    const callbacks = [...frames.values()]; frames.clear();
    for (const callback of callbacks) { callback(time); await Promise.resolve(); }
  }
  try {
    pane.command("mode-source");
    await until(() => !!root.querySelector(".cm-editor"), "Source editor did not mount");
    const view = EditorView.findFromDOM(root.querySelector(".cm-editor")!)!;
    let measured = false;
    view.requestMeasure({ read: () => undefined, write: () => {
      queueMicrotask(() => { view.scrollDOM.scrollTop = 500; measured = true; });
    } });
    for (let i = 0; i < 4; i++) await frame();
    assert(measured, "First editor measurement did not run");
    assert(view.scrollDOM.scrollTop === 500, "Pane entry restored a stale anchor after the reader scrolled");
  } finally {
    pane.suspend();
    window.requestAnimationFrame = request;
    window.cancelAnimationFrame = cancel;
  }

  const crlf = "\uFEFF" + input.text.replaceAll("\n", "\r\n");
  const restoredId = makeDocumentId(3);
  await pane.load({ ...input.rendered, documentId: restoredId, paneId: makePaneId(0), revisionId: makeRevisionId(0), path: "/tmp/restore.md", name: "restore.md", baseUrl: "file:///tmp/", text: crlf, intent: "read" });
  const reader = root.querySelector<HTMLElement>("#read-scroll")!;
  await until(() => reader.scrollHeight > reader.clientHeight * 2, "The reader did not lay out the long document");
  reader.scrollTop = (reader.scrollHeight - reader.clientHeight) / 2;
  const anchor = pane.readPosition();
  assert(anchor?.kind === "line", "Expected a reading anchor halfway down");
  pane.command("mode-source");
  await until(() => {
    const dom = root.querySelector(".cm-editor");
    const view = dom && EditorView.findFromDOM(dom);
    return !!view && view.state.doc.lineAt(view.state.selection.main.head).number === anchor.line + 1;
  }, "Read to Edit left the caret outside the passage");
  const editor = EditorView.findFromDOM(root.querySelector(".cm-editor")!)!;
  assert(editor.state.selection.main.head === editor.state.doc.line(anchor.line + 1).from, "Caret missed the start of the anchor line");
  const line = editor.state.doc.lines - 2;
  await pane.navigate({ kind: "line", line });
  assert(editor.state.selection.main.head === editor.state.doc.line(line).from, "Line navigation used CRLF byte offsets");
  await pane.navigate({ kind: "heading", heading: "title" });
  assert(editor.state.selection.main.head === 0, "Heading jump counted the byte order mark");
  pane.suspend();

  // A tab left right after typing and opened again: its fold is still there, the MDX ranges sit on
  // the current text, and the text typed since the last parse is parsed once.
  const text = "# One\n\nBody one.\n\n<Card title=\"a\" />\n\n# Two\n\nBody two.\n\n# Three\n\nEnd.\n";
  const parsed: string[] = [];
  const mdx = (source: string) => { const ranges = findMdxRanges(source); return { ranges: [...ranges], ...(ranges.error ? { error: ranges.error } : {}) }; };
  Object.assign((window as unknown as { simplemd: object }).simplemd, { mdxRanges: async (source: string) => { parsed.push(source); return mdx(source); } });
  const payload = { title: "note", blocks: [], mdx: mdx(text), documentId: makeDocumentId(2), paneId: makePaneId(0), revisionId: makeRevisionId(0), path: "/tmp/note.mdx", name: "note.mdx", baseUrl: "file:///tmp/", text, intent: "read" as const };
  await pane.load(payload);
  pane.command("mode-source");
  await until(() => !!root.querySelector(".cm-editor"), "The MDX editor did not mount");
  const first = EditorView.findFromDOM(root.querySelector(".cm-editor")!)!;
  first.dispatch({ selection: { anchor: text.indexOf("Body two") } });
  pane.command("fold");
  const folded = foldedRanges(first.state).iter();
  assert(folded.value && folded.from === text.indexOf("# Two") + 5, "The section did not fold");
  const foldedTo = folded.to;
  const typed = "<New />\n\n";
  first.dispatch({ changes: { from: 0, insert: typed }, userEvent: "input.type" });
  const retained = pane.suspend();
  assert(!parsed.length, "The edit was parsed before the tab was left");
  await pane.load({ ...payload, text: retained.state.readText, revisionId: retained.state.revisionId }, retained);
  await until(() => !!root.querySelector(".cm-editor"), "The returning editor did not mount");
  const second = EditorView.findFromDOM(root.querySelector(".cm-editor")!)!;
  const now = second.state.doc.toString(), fold = foldedRanges(second.state).iter();
  const card = getMdxRanges(second.state).find(range => now.slice(range.start, range.end).startsWith("<Card"));
  const tabReturn = {
    text: now === typed + text,
    fold: !!fold.value && fold.from === now.indexOf("# Two") + 5 && fold.to === foldedTo + typed.length && !!root.querySelector(".cm-foldPlaceholder"),
    rangesOnCurrentText: !!card && card.start === now.indexOf("<Card"),
    reparsed: false, newTagFound: false,
  };
  await until(() => parsed.length > 0, "The returning tab did not parse its current text").catch(() => undefined);
  tabReturn.reparsed = parsed.length === 1 && parsed[0] === now;
  await until(() => getMdxRanges(second.state).some(range => range.start === 0), "The new tag was not found").catch(() => undefined);
  tabReturn.newTagFound = getMdxRanges(second.state).some(range => range.start === 0 && now.slice(range.start, range.end) === "<New />");
  pane.suspend();
  return { measured: true, scrolled: true, tabReturn };
}
Object.assign(globalThis, { CorpusBrowser: { runBatch } });
