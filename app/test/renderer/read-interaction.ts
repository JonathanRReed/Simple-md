import { EditorView } from "@codemirror/view";
import { createEditor } from "../../src/renderer/editor";
import { createRenderCore } from "../../src/shared/render-core";
import { readSearchRanges } from "../../src/renderer/read-search";
import { openReadFind, closeReadFind } from "../../src/renderer/ui";
import { createPane } from "../../src/renderer/pane";
import { applyDocumentStyle } from "../../src/renderer/document-style";
import { DEFAULT_SETTINGS, makeDocumentId, makePaneId, makeRevisionId } from "../../src/shared/types";
import type { RenderedBlocks } from "../../src/shared/render-core";

const pause = (ms = 100) => new Promise(resolve => setTimeout(resolve, ms));

export async function runBatch(input: { text: string; table: string; file: string; baseUrl: string; rendered: RenderedBlocks; html: string; css: string }) {
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  document.body.dataset.platform = "darwin";
  const base = document.createElement("base"); base.href = input.baseUrl; document.head.append(base);
  const style = document.createElement("style"); style.textContent = input.css + "\n#stage .prose > .block { content-visibility: visible; }"; document.head.append(style);
  const template = document.querySelector<HTMLTemplateElement>("#pane-template")!;
  const stage = document.querySelector<HTMLElement>("#stage")!;
  stage.dataset.panes = "1";
  const root = template.content.firstElementChild!.cloneNode(true) as HTMLElement;
  for (const element of root.querySelectorAll<HTMLElement>("[id]")) element.dataset.element = element.id;
  stage.append(root);
  const settings = { ...DEFAULT_SETTINGS, outlineRail: false };
  applyDocumentStyle(settings);
  const writes: string[] = [];
  let deny = false;
  const clipboard: { text: string; html?: string }[] = [];
  Object.defineProperty(navigator, "clipboard", { value: { writeText: async () => {} } });
  Object.assign(window, { simplemd: {
    writingContext() {}, proseCounts: async () => ({ document: { words: 0, characters: 0 }, minutes: 1 }),
    perfMarker() {}, documentReady() {}, paneMode() {}, releaseView() {}, editing() {}, setDirty() {},
    changes: async () => ({ kind: null, generation: 0, changes: { changed: [], deleted: [] } }),
    readFindText: async () => "needle",
    renderBlocks: async () => input.rendered,
    readImageStatus: async () => "missing",
    renderClipboard: async () => input.rendered.blocks,
    writeClipboard: async (text: string, html?: string) => {
      if (deny) throw new Error("Clipboard denied");
      writes.push(text); clipboard.push({ text, html });
    },
  } });
  const pane = createPane(root, makePaneId(0), { active: () => true, changed() {}, tabs: () => [] });
  pane.settings(settings);
  await pane.load({ ...input.rendered, documentId: makeDocumentId(1), paneId: makePaneId(0), revisionId: makeRevisionId(0),
    path: input.file, name: "read-interaction.md", baseUrl: input.baseUrl, text: input.text, intent: "read" });
  const $ = <T extends HTMLElement = HTMLElement>(selector: string) => document.querySelector<T>(selector)!;
  const scroller = $<HTMLElement>("#read-scroll");
  scroller.style.overflowAnchor = "none";
  const toast = $("#toast");
  const reference = $<HTMLAnchorElement>("a[data-footnote-ref]");
  const previewText = () => document.querySelector("[role=tooltip]")?.textContent;
  reference.dispatchEvent(new PointerEvent("pointerover", { bubbles: true }));
  await pause(130);
  const hoveredFootnote = previewText() === "The footnote has plain preview text.";
  const tip = document.querySelector<HTMLElement>("[role=tooltip]")!;
  reference.dispatchEvent(new PointerEvent("pointerout", { bubbles: true, relatedTarget: tip }));
  tip.dispatchEvent(new PointerEvent("pointerenter", { bubbles: true }));
  await pause(210);
  const bridgedHover = previewText() === "The footnote has plain preview text." && getComputedStyle(tip).pointerEvents === "auto";
  tip.dispatchEvent(new PointerEvent("pointerleave", { bubbles: true }));
  await pause(210);
  const endedHover = bridgedHover && !previewText();
  reference.focus();
  reference.dispatchEvent(new FocusEvent("focusin", { bubbles: true }));
  const focusedFootnote = previewText() === "The footnote has plain preview text.";
  reference.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
  const dismissedFootnote = !previewText() && document.activeElement === reference;
  reference.click();
  const footnotePreview = hoveredFootnote && endedHover && focusedFootnote && dismissedFootnote
    && document.activeElement?.id === "user-content-fn-1";
  pane.command("nav-back");
  const missingLink = $("#doc a[href$='not-a-heading']");
  const destination = $("#doc a[href$='destination']");
  const start = scroller.scrollTop;
  missingLink.click();
  const missing = $("#nav-back").hidden && !!toast.textContent && scroller.scrollTop === start;
  destination.click();
  await pause();
  const jumped = scroller.scrollTop;
  pane.command("nav-back");
  missingLink.click();
  pane.command("nav-forward");
  await pause();
  const forward = jumped > start + 30 && Math.abs(scroller.scrollTop - jumped) < 24;
  destination.focus();
  pane.command("find");
  await pause();
  pane.command("find-next");
  await pause();
  const matchTop = scroller.scrollTop;
  const earlier = document.createElement("p"); earlier.textContent = "needle inserted";
  $("#doc .block")!.prepend(earlier);
  $("#doc .copy-code").textContent = "Copy code";
  await pause();
  const match = $("#find-count").textContent;
  const scrollChanges = scroller.scrollTop === matchTop ? 0 : 1;
  $("#find-input").dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
  const focus = document.activeElement === destination;
  const copy = $("#doc .copy-code");
  copy.click();
  await pause();
  const copied = writes.length === 1 && writes[0] === "const value = 42;\n" && /copied/i.test(toast.textContent ?? "");
  deny = true;
  copy.click();
  await pause();
  const denied = writes.length === 1 && /couldn.t copy/i.test(toast.textContent ?? "");
  pane.command("find-next");
  const closedRange = [...(CSS.highlights.get("read-current") ?? [])][0];
  const closedNext = closedRange?.startContainer.parentElement?.textContent === "needle inserted"
    && $("#findbar").hidden && document.activeElement === destination;
  pane.command("find-previous");
  const closedPrevious = [...(CSS.highlights.get("read-current") ?? [])][0]?.startContainer.parentElement?.textContent === "needle second";

  pane.command("find");
  await pause();
  const rememberedMatch = $("#find-count").textContent === "3 of 3";
  const tab = document.createElement("button");
  document.body.append(tab);
  tab.focus();
  closeReadFind();
  const retainedTabFocus = document.activeElement === tab;
  tab.remove();

  const article = $("#doc");
  const fixture = document.createElement("section");
  const paragraph = document.createElement("p");
  const emphasis = document.createElement("em");
  emphasis.textContent = "gamma";
  paragraph.append("alpha\n  beta ", emphasis, document.createElement("br"), "delta");
  const separate = document.createElement("div");
  separate.append("not", document.createElement("div"), "joined");
  fixture.append(paragraph, separate);
  const softBreak = readSearchRanges(fixture, "alpha beta gamma")[0]?.toString() === "alpha\n  beta gamma";
  const hardBoundaries = readSearchRanges(fixture, "gammadelta").length === 0
    && readSearchRanges(fixture, "gamma delta").length === 0
    && readSearchRanges(fixture, "notjoined").length === 0;

  const pre = document.createElement("pre");
  const span = document.createElement("span");
  span.textContent = "endpoint";
  pre.append("a".repeat(320), span);
  article.append(pre);
  openReadFind(article, () => {}, "endpoint");
  const horizontal = pre.scrollLeft > 0 && span.getBoundingClientRect().right <= pre.getBoundingClientRect().right + 1;
  closeReadFind();
  pre.remove();

  const tableOverflow: number[] = [];
  let tableRegion = true, tableKeyboard = true;
  const tables = [...article.querySelectorAll("table")];
  for (const readingStyle of ["editorial", "github"] as const) {
    applyDocumentStyle({ ...settings, readingStyle });
    for (const width of [320, 480, 960]) {
      stage.style.width = `${width}px`;
      await pause();
      tableOverflow.push(scroller.scrollWidth - scroller.clientWidth);
      const scroll = tables[0]!.closest<HTMLElement>("[role=region]");
      tableRegion &&= !!scroll?.getAttribute("aria-label") && scroll.tabIndex === 0
        && tables[0]!.rows[1]?.cells.length === 12 && !tables[1]!.closest("[role=region]");
      scroll?.focus({ preventScroll: true });
      if (scroll) scroll.scrollTo({ left: scroll.scrollWidth });
      tableKeyboard &&= !!scroll && document.activeElement === scroll
        && tables[0]!.rows[1]!.cells[11]!.getBoundingClientRect().right <= scroll.getBoundingClientRect().right + 1;
    }
  }
  const code = copy.parentElement!.querySelector("pre")!;
  const codeLayout = copy.getBoundingClientRect().bottom <= code.getBoundingClientRect().top;
  const core = createRenderCore();
  const host = document.createElement("div");
  host.style.width = "320px"; root.append(host);
  const text = "Before\n\n" + input.table + "\nAfter";
  const edit = createEditor(host, { mode: "live", text, host: { baseUrl: () => null, openLink() {}, renderFragment: source => core.renderFragment(source, undefined) },
    onChange() {}, onScroll() {}, onImages: async () => null });
  const view = EditorView.findFromDOM(host.querySelector(".cm-editor")!)!;
  view.dispatch({ selection: { anchor: text.length } });
  await pause(200);
  const liveRegion = host.querySelector<HTMLElement>(".cm-rendered-table [role=region]");
  const liveTable = !!liveRegion && liveRegion.scrollWidth > liveRegion.clientWidth && liveRegion.tabIndex === 0;
  edit.destroy();
  host.remove();
  deny = false;
  tables[1]!.focus({ preventScroll: true });
  const tableCell = tables[1]!.rows[1]!.cells[1]!;
  tableCell.append(document.createElement("br"), document.createTextNode("continued"));
  const tableWrites = writes.length;
  tables[1]!.dispatchEvent(new KeyboardEvent("keydown", { key: "C", metaKey: true, shiftKey: true, bubbles: true, cancelable: true }));
  const tableTSV = document.activeElement === tables[1] && writes.length === tableWrites + 1 && writes.at(-1) === "A\tB\n1\t2 continued";
  tableCell.replaceChildren("2");
  tables[2]!.focus({ preventScroll: true });
  tables[2]!.dispatchEvent(new KeyboardEvent("keydown", { key: "C", metaKey: true, shiftKey: true, bubbles: true, cancelable: true }));
  const spannedTSV = writes.at(-1);
  const selection = window.getSelection()!;
  selection.selectAllChildren(article);
  pane.command("copy-html");
  await pause();
  const copiedHTML = clipboard.at(-1)!.text;
  selection.removeAllRanges();
  pane.command("copy-formatted");
  await pause();
  const formatted = clipboard.at(-1)!;
  const safeMarkup = (markup: string) => {
    const dom = new DOMParser().parseFromString(markup, "text/html");
    const links = [...dom.querySelectorAll("a")];
    return !markup.includes("file:") && links.find(link => link.textContent === "Local note")?.getAttribute("href") === null
      && links.some(link => link.textContent === "Remote note" && link.getAttribute("href") === "https://example.test/remote")
      && links.some(link => link.textContent === "Heading" && link.getAttribute("href")?.startsWith("#"))
      && dom.querySelector("source")?.getAttribute("srcset") === "https://example.test/remote.png 2x"
      && dom.querySelector("img[alt='Local alt']")?.getAttribute("src") === null
      && dom.querySelector("picture img")?.getAttribute("alt") === "Picture alt";
  };
  const clipboardHTML = safeMarkup(copiedHTML);
  const clipboardFormatted = !!formatted.html && safeMarkup(formatted.html)
    && formatted.text.includes("Local note Remote note Heading Local alt") && formatted.text.includes("Picture alt");
  const inline = [...article.querySelectorAll("em")].find(node => node.textContent === "chosen and extra")!;
  const partial = document.createRange();
  partial.setStart(inline.firstChild!, 0);
  partial.setEnd(inline.firstChild!, 7);
  selection.addRange(partial);
  pane.command("copy-html"); await pause();
  const selectedHTML = clipboard.at(-1)!.text;
  pane.command("copy-formatted"); await pause();
  const selectedFormatted = clipboard.at(-1)!;
  pane.command("copy-markdown"); await pause();
  const exactRichSelection = selectedHTML.includes("<strong><em>chosen </em></strong>")
    && !/prefix|extra|suffix|Before|after/.test(selectedHTML)
    && selectedFormatted.html === selectedHTML && selectedFormatted.text === "chosen "
    && clipboard.at(-1)!.text.includes("Before **prefix *chosen and extra* suffix** after.");
  selection.removeAllRanges();
  const details = article.querySelector("details")!;
  const mathHeading = details.querySelector("h2")!;
  const jump = [...article.querySelectorAll("a")].find(anchor => anchor.textContent === "Jump to math")!;
  jump.focus({ preventScroll: true }); jump.click();
  const disclosed = details.open;
  const keyboardAnchor = document.activeElement === mathHeading && mathHeading.tabIndex === -1;
  const mathAnchor = mathHeading.id === "user-content-café-x2";
  const secondHeading = article.querySelector<HTMLElement>('[id="user-content-répété-1"]')!;
  const copyLink = secondHeading.querySelector<HTMLButtonElement>("button[aria-label='Copy Heading Link']");
  copyLink?.focus({ preventScroll: true });
  copyLink?.click();
  await pause();
  const pasted = writes.at(-1)!;
  const pastedLink = document.createElement("a"); pastedLink.href = pasted; pastedLink.textContent = "Pasted link";
  if (pasted === "#répété-1") { article.append(pastedLink); pastedLink.focus(); pastedLink.click(); }
  const headingCopy = pasted === "#répété-1" && document.activeElement === secondHeading;
  const writeCount = writes.length;
  secondHeading.scrollIntoView({ block: "start" });
  pane.command("outline");
  const outlineInput = $<HTMLInputElement>("#picker-input");
  outlineInput.value = "Répété";
  outlineInput.dispatchEvent(new Event("input"));
  for (const key of ["ArrowUp", "ArrowDown"]) {
    outlineInput.dispatchEvent(new KeyboardEvent("keydown", { key, bubbles: true, cancelable: true }));
  }
  const outlineTextEntry = outlineInput.dispatchEvent(new KeyboardEvent("keydown", { key: "ç", code: "KeyC", altKey: true, bubbles: true, cancelable: true }));
  outlineInput.dispatchEvent(new KeyboardEvent("keydown", { key: "C", metaKey: true, shiftKey: true, bubbles: true, cancelable: true }));
  await pause();
  const outlineCopy = writes.length === writeCount + 1 && writes.at(-1) === "#répété-1";
  outlineInput.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
  pane.settings({ ...settings, remoteImages: false });
  await pause();
  article.querySelector('img[alt="Absent"]')?.dispatchEvent(new Event("error"));
  await pause();
  const labels = [...article.querySelectorAll("[data-reader-image-status]")].map(node => node.getAttribute("aria-label"));
  const imagePlaceholders = labels.includes("Image not found: missing.png (Absent)")
    && labels.includes("Remote image blocked: example.test (Remote)") && labels.includes("Local image blocked: Outside");
  document.documentElement.dataset.theme = "light";
  const isVisible = (alt: string) => {
    const status = article.querySelector(`[aria-label="Remote image blocked: example.test (${alt})"]`);
    return !!status && getComputedStyle(status).display !== "none";
  };
  const lightNotice = isVisible("Light only") && !isVisible("Dark only");
  document.documentElement.dataset.theme = "dark";
  const themedNotices = lightNotice && !isVisible("Light only") && isVisible("Dark only");
  article.querySelector("pre.mermaid")?.scrollIntoView({ block: "center" });
  for (let attempt = 0; attempt < 25 && !article.querySelector(".diagram-error"); attempt++) await pause();
  const mathCopy = article.querySelector<HTMLButtonElement>(".math-error .copy-render-source");
  mathCopy?.click();
  await pause();
  const mathFailure = !!article.querySelector(".math-error")?.textContent?.includes("Unable to render math")
    && writes.at(-1) === "\\frac{";
  const diagramCopy = article.querySelector<HTMLButtonElement>(".diagram-error .copy-render-source");
  diagramCopy?.click();
  await pause();
  const diagramFailure = !!article.querySelector(".diagram-error")?.textContent?.includes("Unable to render diagram")
    && writes.at(-1) === "invalid diagram content";
  const local = [...article.querySelectorAll("a")].find(anchor => anchor.textContent === "Local note")!;
  const remote = [...article.querySelectorAll("a")].find(anchor => anchor.textContent === "Remote note")!;
  local.focus({ preventScroll: true });
  local.dispatchEvent(new FocusEvent("focusin", { bubbles: true }));
  const footerLabel = () => root.querySelector<HTMLElement>("[data-element=link-destination]")?.textContent;
  const relativeDestination = footerLabel() === "next.md";
  remote.dispatchEvent(new PointerEvent("pointerover", { bubbles: true }));
  const remoteDestination = footerLabel() === "https://example.test/remote" && document.activeElement === local;
  remote.dispatchEvent(new PointerEvent("pointerout", { bubbles: true }));
  const restoredDestination = footerLabel() === "next.md";
  pane.command("mode-split");
  for (let attempt = 0; attempt < 20 && !root.querySelector("#preview a"); attempt++) await pause();
  const splitLink = [...root.querySelectorAll<HTMLAnchorElement>("#preview a")].find(anchor => anchor.textContent === "Local note");
  splitLink?.dispatchEvent(new PointerEvent("pointerover", { bubbles: true }));
  const splitDestination = footerLabel() === "next.md";
  splitLink?.dispatchEvent(new PointerEvent("pointerout", { bubbles: true }));
  pane.command("mode-live");
  await pause();
  const liveView = EditorView.findFromDOM(root.querySelector(".cm-editor")!)!;
  liveView.focus();
  liveView.dispatch({ selection: { anchor: input.text.indexOf("Local note") + 4 }, scrollIntoView: true });
  for (let attempt = 0; attempt < 20 && footerLabel() !== "next.md"; attempt++) {
    document.dispatchEvent(new Event("selectionchange"));
    await pause();
  }
  const liveDestination = footerLabel() === "next.md";
  return { footnotePreview, missing, forward, match, scrollChanges, focus, copied, denied, closedNext, closedPrevious, rememberedMatch, retainedTabFocus, softBreak, hardBoundaries, horizontal, tableOverflow, tableRegion, tableKeyboard, tableTSV, spannedTSV, liveTable, codeLayout, exactRichSelection, clipboardHTML, clipboardFormatted, disclosed, keyboardAnchor, mathAnchor, headingCopy, outlineCopy, outlineTextEntry, imagePlaceholders, themedNotices, mathFailure, diagramFailure, relativeDestination, remoteDestination, restoredDestination, splitDestination, liveDestination };
}
Object.assign(globalThis, { CorpusBrowser: { runBatch } });
