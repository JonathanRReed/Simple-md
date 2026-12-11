import { countProse, loadProseMdx } from "../../src/shared/prose-count";
import { EditorView } from "@codemirror/view";
import { foldedRanges } from "@codemirror/language";
import { createEditor, loadBlockCommands } from "../../src/renderer/editor";
import { createPane } from "../../src/renderer/pane";
import { createRenderCore } from "../../src/shared/render-core";
import { DEFAULT_SETTINGS, LIVE_MAX_CHARS, makeDocumentId, makePaneId, makeRevisionId } from "../../src/shared/types";
import { selectedReadProse, selectedSourceRanges } from "../../src/renderer/read-selection";
import { applyDocumentStyle } from "../../src/renderer/document-style";
import { closeOverlays } from "../../src/renderer/ui";

function assert(value: unknown, message: string): asserts value { if (!value) throw new Error(message); }
const pause = (ms = 20) => new Promise(resolve => setTimeout(resolve, ms));
async function until(predicate: () => boolean, message: string) {
  for (let i = 0; i < 250; i++) { if (predicate()) return; await pause(); }
  throw new Error(message);
}
export async function runBatch(input: { html: string; css: string }) {
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  document.body.dataset.platform = "darwin";
  const style = document.createElement("style"); style.textContent = input.css; document.head.append(style);
  applyDocumentStyle({ ...DEFAULT_SETTINGS, uiMotion: "off" });
  const core = createRenderCore();
  const host = { baseUrl: () => null, openLink() {}, renderFragment: (text: string) => core.renderFragment(text, undefined) };
  const parent = document.createElement("div"); parent.style.cssText = "width:600px;height:480px"; document.body.append(parent);
  const text = "---\ntitle: Hidden\n---\n\n# First\n\nNeedle **words**\n\n| A | B |\n| --- | --- |\n| one | two |\n\n```ts\nconst x = 1\n```\n\n# Last\n\nEnd";
  const editor = createEditor(parent, { text, mode: "live", host, onChange() {}, onScroll() {}, onImages: async () => null });
  const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
  editor.focus(); view.dispatch({ selection: { anchor: text.length } });
  await until(() => !!parent.querySelector(".cm-rendered-table"), "Live table never rendered");
  assert(!parent.querySelector(".cm-foldGutter"), "Folding added a gutter");
  view.dispatch({ selection: { anchor: text.indexOf("Needle") } }); editor.fold("fold");
  assert(foldedRanges(view.state).size === 1, "Heading did not fold from its body");
  await until(() => !parent.querySelector(".cm-rendered-table"), "Folded Live table still has a replacement");
  assert(editor.getText() === text, "Folding changed source");
  editor.find("Needle"); editor.findNext();
  assert(view.state.sliceDoc(view.state.selection.main.from, view.state.selection.main.to) === "Needle", "Find did not select the folded match");
  assert(foldedRanges(view.state).size === 0, "Find did not unfold its match");
  editor.fold("fold-all"); editor.fold("unfold-all");
  view.dispatch({ selection: { anchor: text.length } });
  await until(() => !!parent.querySelector(".cm-rendered-table"), "Unfolding lost Live decorations");
  const selectedTable = "A | B\n--- | ---\none | two";
  editor.setMode("source"); editor.setText(selectedTable); editor.focus();
  view.dispatch({ selection: { anchor: 0, head: selectedTable.indexOf("two") } });
  await until(() => editor.inTable(), "Table selection did not parse");
  editor.table("align-right");
  assert(editor.getText() === "A | B\n--- | ---:\none | two", "Column command used the selection start instead of the cursor");
  editor.undo(); assert(editor.getText() === selectedTable, "Column alignment was not one undo step");
  for (const [anchor, head, expected] of [[0, 14, "Selected words[^1]."], [14, 0, "[^1]Selected words."]] satisfies [number, number, string][]) {
    editor.setText("Selected words."); editor.focus(); view.dispatch({ selection: { anchor, head } });
    // The first block command loads its parser. Later ones run at once.
    await loadBlockCommands();
    editor.block("footnote"); assert(editor.getText().startsWith(expected), "Footnote did not use the active cursor");
    editor.undo(); assert(editor.getText() === "Selected words.", "Footnote was not one undo step");
  }
  editor.setText(text);
  editor.setEditable(false); editor.block("heading-2"); editor.table("insert-table");
  assert(editor.getText() === text, "A writing command changed a read-only file");
  editor.destroy();
  const fallback: boolean[] = [];
  const large = createEditor(parent, { text: "x".repeat(LIVE_MAX_CHARS + 1), mode: "live", host, onChange() {}, onScroll() {}, onImages: async () => null, onLiveFallback: off => fallback.push(off) });
  large.setEditable(true); large.setMode("live"); large.refreshLayout(); await pause();
  assert(fallback.filter(Boolean).length === 1, "Large Live note reported its fallback more than once");
  large.setMode("source"); large.setMode("live");
  assert(fallback.join() === "true,false,true", "Fallback notifications did not follow mode transitions");
  large.destroy(); parent.remove(); closeOverlays();

  const stage = document.querySelector<HTMLElement>("#stage")!; stage.dataset.panes = "1";
  const root = document.querySelector<HTMLTemplateElement>("#pane-template")!.content.firstElementChild!.cloneNode(true) as HTMLElement;
  for (const element of root.querySelectorAll<HTMLElement>("[id]")) element.dataset.element = element.id;
  stage.append(root);
  const clipboard: { text: string; html?: string }[] = [];
  let saved = true, saveCount = 0;
  const imageBytes: number[] = [];
  let droppedImage: { name: string; documentId: number } | undefined;
  let finishDrop: ((path: string) => void) | undefined;
  let finishPaste: ((path: string) => void) | undefined;
  let holdPaste = false;
  Object.assign(window, { simplemd: {
    perfMarker() {}, documentReady() {}, paneMode() {}, releaseView() {}, editing() {}, setDirty() {}, edit() {}, proseCounts: async (text: string, selection: { from: number; to: number } | undefined, mdx: boolean, _id: number, _revision: number, selectedText?: string) => { if (mdx) await loadProseMdx(); return countProse(text, selection, mdx, selectedText); },
    changes: async () => ({ kind: null, generation: 0, changes: { changed: [], deleted: [] } }),
    renderBlocks: (text: string) => core.renderBlocks(text, "/tmp/writing.md"), renderFragment: host.renderFragment,
    readFindText: async () => "", writeFindText: async () => {},
    menuCommands: async () => [], invokeMenu: async () => {},
    writeClipboard: async (text: string, html?: string) => { clipboard.push({ text, html }); },
    renderClipboard: async (text: string) => (await core.renderBlocks(text, "/tmp/writing.md")).blocks,
    pasteMarkdown: async () => "## Pasted\n\n**Text**",
    save: async (text: string, _dialog: boolean, documentId: ReturnType<typeof makeDocumentId>) => {
      saveCount++;
      return saved ? { documentId, revisionId: makeRevisionId(0), path: "/tmp/draft.md", name: "draft.md", baseUrl: "file:///tmp/", text } : null;
    },
    saveImage: async (bytes: Uint8Array) => {
      if (holdPaste) return new Promise<string>(resolve => { finishPaste = resolve; });
      imageBytes.push(...bytes);
      return "assets/draft-image.png";
    },
    pickImage: async () => "project.png",
    insertDroppedImage: async (file: File, documentId: number) => {
      droppedImage = { name: file.name, documentId };
      if (file.name === "project.png") return "project.png";
      if (file.name === "slow.png") return new Promise<string>(resolve => { finishDrop = resolve; });
    },
  } });
  const pane = createPane(root, makePaneId(0), { active: () => true, changed() {}, tabs: () => [] });
  pane.settings({ ...DEFAULT_SETTINGS, autosave: false, outlineRail: false });
  const readText = "# Title\n\nFirst **words** [link][site]\n\n```\nnot prose\n```\n\n- [ ] Task\n  - [ ] Nested\n\n[site]: https://example.test\n";
  const rendered = await core.renderBlocks(readText, "/tmp/writing.md");
  const id = makeDocumentId(1);
  await pane.load({ ...rendered, documentId: id, paneId: makePaneId(0), revisionId: makeRevisionId(0), path: "/tmp/writing.md", name: "writing.md", baseUrl: "file:///tmp/", text: readText, intent: "read" });
  const hint = root.querySelector<HTMLElement>('[data-element="hint"]')!;
  await until(() => hint.textContent?.includes("6 words") === true, "Read footer did not count prose in its worker");
  assert(!hint.hidden && hint.textContent?.includes("characters"), "Counter is hidden or lacks characters");
  const article = root.querySelector<HTMLElement>('[data-element="doc"]')!;
  const paragraph = [...article.querySelectorAll("p")].find(node => node.textContent?.startsWith("First"))!;
  const range = document.createRange(); range.selectNodeContents(paragraph);
  const selection = window.getSelection()!; selection.removeAllRanges(); selection.addRange(range);
  const sourceRanges = selectedSourceRanges(article, readText, selection);
  assert(sourceRanges.length === 1 && readText.slice(sourceRanges[0]!.from, sourceRanges[0]!.to).startsWith("First **words**"), "Read selection lacks original source range");
  pane.command("copy-markdown"); await until(() => clipboard.length === 1, "Read Markdown copy did not write");
  assert(clipboard[0]!.text === "First **words** [link][site]\n", "Read copy lost markup or copied unrelated blocks");
  pane.command("copy-html"); await until(() => clipboard.length === 2, "HTML copy did not write");
  assert(clipboard[1]!.text.includes("<strong>words</strong>") && clipboard[1]!.html === undefined, "HTML copy is not HTML text");
  assert(clipboard[1]!.text.includes('href="https://example.test"'), "Read HTML copy lost its reference-link context");
  pane.command("copy-formatted"); await until(() => clipboard.length === 3, "Formatted copy did not write");
  assert(clipboard[2]!.html?.includes("<strong>words</strong>") && clipboard[2]!.text.includes("First words link"), "Formatted copy lacks rich or plain formats");
  await until(() => hint.textContent?.includes("selected") === true, "Read selection count did not update");
  const partial = document.createRange(); partial.selectNodeContents(paragraph.querySelector("strong")!);
  selection.removeAllRanges(); selection.addRange(partial);
  assert(selectedReadProse(article, selection) === "words", "Partial Read selection counted its whole block");
  await until(() => hint.textContent?.startsWith("1 word · 5 characters selected") === true, "Partial Read selection count is wrong");
  const codeRange = document.createRange(); codeRange.selectNodeContents(article.querySelector("pre code")!);
  selection.removeAllRanges(); selection.addRange(codeRange);
  assert(selectedReadProse(article, selection) === "", "Selected code counted as prose");
  selection.removeAllRanges();
  const nested = article.querySelector<HTMLElement>(".task-list-item .task-list-item")!;
  const nestedRange = document.createRange(); nestedRange.selectNodeContents(nested);
  selection.addRange(nestedRange); pane.command("toggle-task");
  await until(() => article.querySelector<HTMLInputElement>(".task-list-item .task-list-item input")?.checked === true, "Selected nested Read task did not toggle");
  assert(pane.flush().text === readText.replace("  - [ ] Nested", "  - [x] Nested"), "Nested task selection toggled its parent");
  selection.removeAllRanges(); pane.command("undo");
  await until(() => article.querySelector<HTMLInputElement>(".task-list-item .task-list-item input")?.checked === false && pane.flush().text === readText, "Nested Read task undo did not restore its marker");
  const task = article.querySelector<HTMLElement>(".task-list-item")!;
  task.querySelector<HTMLInputElement>("input.task-list-item-checkbox")!.focus(); pane.command("toggle-task");
  await until(() => pane.flush().text === readText.replace("[ ]", "[x]"), "Focused Read task did not toggle exactly its marker");
  pane.command("undo");
  await until(() => pane.flush().text === readText, "Read task edit was not undoable");
  pane.command("mode-source");
  await until(() => !!root.querySelector(".cm-content"), "Source editor did not mount");
  const paneView = EditorView.findFromDOM(root.querySelector(".cm-editor")!)!;
  await until(() => document.activeElement === root.querySelector(".cm-content"), "Editor did not focus");
  paneView.dispatch({ selection: { anchor: readText.indexOf("words"), head: readText.indexOf("words") + 5 } });
  await until(() => hint.textContent?.includes("1 word · 5 characters selected") === true, "Editor selection count is wrong");
  assert(!hint.hidden, "Source counter is hidden");
  pane.command("paste-markdown");
  await until(() => pane.flush().text.includes("## Pasted"), "HTML paste did not insert Markdown");
  pane.command("mode-read"); await until(() => root.dataset.view === "read", "Read did not mount");
  pane.command("find-replace");
  await until(() => document.activeElement === root.querySelector('[name="search"]'), "Replace did not switch from Read and focus empty search input");
  const replaceSearch = root.querySelector<HTMLInputElement>('[name="search"]')!;
  replaceSearch.value = "Title";
  replaceSearch.dispatchEvent(new Event("change", { bubbles: true }));
  pane.command("find-replace");
  await until(() => document.activeElement === root.querySelector('[name="replace"]'), "Replace did not focus replace input when search already has text");
  closeOverlays();
  pane.command("go-to-line");
  await until(() => !!root.querySelector(".cm-goto-line"), "Go to Line panel did not open");

  pane.suspend();
  const hostile = 'Hello **bold**\n\n<img src="https://example.test/a.png" onerror="alert(1)"><script>alert(2)</script><a href="javascript:alert(3)">Link</a>';
  const hostileBlocks = await core.renderBlocks(hostile, "/tmp/clipboard.md");
  pane.settings({ ...DEFAULT_SETTINGS, autosave: false, outlineRail: false, remoteImages: false });
  await pane.load({ ...hostileBlocks, documentId: makeDocumentId(3), paneId: makePaneId(0), revisionId: makeRevisionId(0), path: "/tmp/clipboard.md", name: "clipboard.md", baseUrl: "file:///tmp/", text: hostile, intent: "read" });
  const copied = clipboard.length; pane.command("copy-html");
  await until(() => clipboard.length > copied, "Author-HTML copy did not write");
  assert(!/<script|onerror|javascript:/i.test(clipboard.at(-1)!.text), "Clipboard serialization bypassed author HTML sanitization");
  assert(clipboard.at(-1)!.text.includes("<strong>bold</strong>"), "Sanitized copy lost generated Markdown");

  pane.suspend();
  const draft = "- [ ] Draft task";
  await pane.load({ ...await core.renderBlocks(draft, null), documentId: makeDocumentId(4), paneId: makePaneId(0), revisionId: makeRevisionId(0), path: null, name: "Untitled.md", baseUrl: null, text: draft, intent: "read" });
  const draftBox = article.querySelector<HTMLInputElement>(".task-list-item-checkbox")!;
  draftBox.focus();
  assert(document.activeElement === draftBox, "Untitled Read task did not accept focus");
  pane.command("toggle-task");
  await until(() => pane.flush().text === "- [x] Draft task", "Keyboard toggle did not edit the untitled task");

  // The browser File remains alive across Save, and cancellation leaves the source alone.
  pane.suspend();
  const empty = await core.renderBlocks("", null);
  await pane.load({ ...empty, documentId: makeDocumentId(2), paneId: makePaneId(0), revisionId: makeRevisionId(0), path: null, name: "Untitled.md", baseUrl: null, text: "", intent: "edit" });
  const paste = () => {
    const data = new DataTransfer(); data.items.add(new File([new Uint8Array([1, 2, 3])], "image.png", { type: "image/png" }));
    (root.querySelector(".cm-content") as HTMLElement).focus();
    root.querySelector(".cm-content")!.dispatchEvent(new ClipboardEvent("paste", { clipboardData: data, bubbles: true, cancelable: true }));
  };
  saved = false; paste();
  await until(() => saveCount === 1, "Unsaved paste did not request Save");
  await until(() => document.querySelector("#toast")?.textContent?.includes("not inserted") === true, "Canceled Save did not explain image loss");
  assert(pane.flush().text === "" && imageBytes.length === 0, "Canceled paste inserted or saved an image");
  saved = true; paste();
  await until(() => pane.flush().text.includes("![](assets/draft-image.png)"), "Successful Save did not finish pending paste");
  assert(imageBytes.join() === "1,2,3" && saveCount === 2, "Pending image bytes were lost");
  pane.command("insert-image");
  await until(() => pane.flush().text.includes("![](project.png)"), "Image chooser did not insert a link");
  // The caret waits in the empty description, so the next thing typed describes the image.
  const imageView = EditorView.findFromDOM(root.querySelector(".cm-editor")!)!;
  const inserted = imageView.state.doc.toString().indexOf("![](project.png)");
  assert(imageView.state.selection.main.empty && imageView.state.selection.main.head === inserted + 2, `Insert Image left the caret at ${imageView.state.selection.main.head - inserted}, not in the description`);
  imageView.dispatch(imageView.state.replaceSelection("A chart"));
  assert(pane.flush().text.includes("![A chart](project.png)"), "Typing after Insert Image did not fill the description");
  const drop = (name: string) => {
    const data = new DataTransfer();
    data.items.add(new File([new Uint8Array([4])], name, { type: "image/png" }));
    const line = imageView.contentDOM.querySelector(".cm-line")!.getBoundingClientRect();
    imageView.contentDOM.dispatchEvent(new DragEvent("drop", {
      dataTransfer: data, bubbles: true, cancelable: true, clientX: line.left + 1, clientY: line.top + line.height / 2,
    }));
  };
  drop("project.png");
  await until(() => pane.flush().text.includes("![](project.png)"), "Dropping a local image did not insert the same path as the chooser");
  assert(droppedImage?.name === "project.png" && droppedImage.documentId === 2, "Drop was sent to the wrong document");
  assert(imageBytes.join() === "1,2,3", "Dropping a local image also copied its bytes");
  drop("in-memory.png");
  await until(() => imageBytes.includes(4), "A drop without a disk path did not save its bytes");
  holdPaste = true;
  paste();
  await until(() => !!finishPaste, "The screenshot paste did not begin");
  pane.transition(true);
  finishPaste!("assets/screenshot.png");
  await pause();
  assert(!pane.flush().text.includes("screenshot.png"), "Screenshot paste edited the file while it was frozen");
  pane.transition(false);
  await until(() => pane.flush().text.includes("![](assets/screenshot.png)"), "Screenshot link was lost during the window transition");
  drop("slow.png");
  await until(() => !!finishDrop, "The slow drop did not begin");
  pane.suspend();
  const next = "A different document";
  await pane.load({ ...empty, documentId: makeDocumentId(5), paneId: makePaneId(0), revisionId: makeRevisionId(0), path: "/tmp/next.md", name: "next.md", baseUrl: "file:///tmp/", text: next, intent: "edit" });
  finishDrop!("slow.png");
  await pause();
  assert(pane.flush().text === next, "A drop that finished after a tab switch edited the next document");
  assert(document.querySelector("#toast")?.textContent?.includes("slow.png"), "A saved image without a link was not reported");
  pane.suspend(); root.remove();
  return { counter: true, folding: true, copy: true, images: true, panels: true };
}

Object.assign(globalThis, { CorpusBrowser: { runBatch } });
