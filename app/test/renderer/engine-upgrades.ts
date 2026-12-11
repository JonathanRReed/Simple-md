import { EditorSelection } from "@codemirror/state";
import { EditorView } from "@codemirror/view";
import { getSearchQuery, SearchQuery, setSearchQuery } from "@codemirror/search";
import { createEditor } from "../../src/renderer/editor";
import { showReadImage } from "../../src/renderer/read-image-view";
import { createWindowChrome } from "../../src/renderer/window-chrome";
import { createOutlineRail } from "../../src/renderer/outline-rail";
import { revealReadMatch } from "../../src/renderer/read-search";
import { createRenderCore } from "../../src/shared/render-core";
import { DEFAULT_SETTINGS } from "../../src/shared/types";
import { applyDocumentStyle } from "../../src/renderer/document-style";

function assert(value: unknown, message: string): asserts value { if (!value) throw new Error(message); }
const pause = (ms = 25) => new Promise(resolve => setTimeout(resolve, ms));
async function until(predicate: () => boolean, message: string) {
  for (let i = 0; i < 200; i++) { if (predicate()) return; await pause(10); }
  throw new Error(message);
}

export async function runBatch(input: { html: string; css: string }) {
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  document.body.dataset.platform = "darwin";
  const style = document.createElement("style"); style.textContent = input.css; document.head.append(style);
  applyDocumentStyle({ ...DEFAULT_SETTINGS, uiMotion: "off" });
  const core = createRenderCore();
  const host = { baseUrl: () => null, openLink() {}, renderFragment: (text: string) => core.renderFragment(text, undefined) };

  // 1. Upgraded Image Lightbox
  {
    const scroller = document.createElement("div");
    scroller.style.cssText = "width:500px;height:400px;overflow:auto";
    document.body.append(scroller);
    const makeSvg = (w: number, h: number, color: string) =>
      `data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><rect width="100%" height="100%" fill="${color}"/></svg>`)}`;
    const img1 = document.createElement("img");
    img1.setAttribute("data-read-image-view", "");
    img1.alt = "First diagram";
    img1.src = makeSvg(320, 180, "#2266aa");
    const img2 = document.createElement("img");
    img2.setAttribute("data-read-image-view", "");
    img2.alt = "Second diagram";
    img2.src = makeSvg(640, 480, "#aa4422");
    scroller.append(img1, img2);
    await Promise.all([img1.decode(), img2.decode()]);

    const close = showReadImage(img1, scroller);
    assert(close, "Lightbox did not open");
    const dialog = document.querySelector<HTMLDialogElement>("dialog.read-image-view")!;
    assert(dialog.open, "Lightbox dialog is not open");
    const liveImg = dialog.querySelector<HTMLImageElement>("img.read-image-media")!;
    assert(liveImg && liveImg.src === img1.currentSrc, "Lightbox did not render a live <img>");
    assert(dialog.querySelector(".read-image-caption")?.textContent === "First diagram", "Caption missing");
    assert(dialog.querySelector(".read-image-dims")?.textContent === "320 × 180", "Dimensions readout wrong");
    assert(dialog.querySelector(".read-image-counter")?.textContent === "1 / 2", "Gallery counter wrong");

    // Click image toggles Fit <-> Actual Size (100%)
    liveImg.click();
    assert(dialog.classList.contains("actual-size") && dialog.querySelector('[aria-label="Toggle actual size"]')?.textContent === "100%", "Click on image did not toggle Actual Size");
    dialog.dispatchEvent(new KeyboardEvent("keydown", { key: "+", bubbles: true, cancelable: true }));
    assert(dialog.querySelector('[aria-label="Toggle actual size"]')?.textContent === "125%", "Zoom in failed");
    dialog.dispatchEvent(new KeyboardEvent("keydown", { key: "-", bubbles: true, cancelable: true }));
    assert(dialog.querySelector('[aria-label="Toggle actual size"]')?.textContent === "100%", "Zoom out failed");
    dialog.dispatchEvent(new KeyboardEvent("keydown", { key: "0", bubbles: true, cancelable: true }));
    assert(!dialog.classList.contains("actual-size") && dialog.querySelector('[aria-label="Toggle actual size"]')?.textContent === "Fit", "0 reset failed");

    // ArrowRight cycles to second image
    dialog.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true, cancelable: true }));
    assert(dialog.querySelector(".read-image-caption")?.textContent === "Second diagram", "ArrowRight did not cycle image");
    assert(dialog.querySelector(".read-image-dims")?.textContent === "640 × 480", "Second image dimensions wrong");
    assert(dialog.querySelector(".read-image-counter")?.textContent === "2 / 2", "Gallery counter did not advance");

    // Backdrop click closes dialog
    dialog.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    assert(!dialog.isConnected, "Backdrop click did not close lightbox");
    scroller.remove();
  }

  // 2. Find preserves flags, empty count is "", and index works past 1000 matches
  {
    const parent = document.createElement("div");
    parent.style.cssText = "width:600px;height:400px";
    document.body.append(parent);
    const repeated = "alpha ".repeat(1_020);
    const editor = createEditor(parent, { text: repeated, mode: "source", host, onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus();
    editor.find();
    await until(() => !!parent.querySelector(".search-count"), "Search count output missing");
    assert(parent.querySelector(".search-count")!.textContent === "", `Empty search showed "${parent.querySelector(".search-count")!.textContent}"`);

    view.dispatch({ effects: setSearchQuery.of(new SearchQuery({ search: "old", caseSensitive: true, wholeWord: true, replace: "beta" })) });
    editor.find("alpha");
    assert(editor.searchQuery() === "alpha", `Expected searchQuery() === "alpha", got "${editor.searchQuery()}"`);
    const preserved = getSearchQuery(view.state);
    assert(preserved.search === "alpha" && preserved.caseSensitive && preserved.wholeWord && preserved.replace === "beta", "find() reset existing SearchQuery flags");
    await until(() => parent.querySelector(".search-count")?.textContent === "1000+ matches", "1000+ count missing");

    // collapseSelection(): false on single empty caret, true on non-empty range, true on multi-cursor
    view.dispatch({ selection: { anchor: 0 } });
    assert(editor.collapseSelection() === false, "collapseSelection should return false for single empty cursor");
    view.dispatch({ selection: { anchor: 0, head: 5 } });
    assert(editor.collapseSelection() === true && view.state.selection.main.empty && view.state.selection.main.head === 5, "collapseSelection did not collapse range to main head");
    view.dispatch({ selection: EditorSelection.create([EditorSelection.cursor(2), EditorSelection.cursor(12)], 1) });
    assert(editor.collapseSelection() === true && view.state.selection.ranges.length === 1 && view.state.selection.main.head === 12, "collapseSelection did not collapse multiple cursors to main head");

    // Select match #1005 (0-based index 1004, each "alpha " is 6 chars)
    const from = 1004 * 6;
    view.dispatch({ selection: { anchor: from, head: from + 5 } });
    await until(() => parent.querySelector(".search-count")?.textContent === "1005 of 1000+", `Expected "1005 of 1000+", got "${parent.querySelector(".search-count")?.textContent}"`);
    editor.destroy();
    parent.remove();
  }

  // 3. Live drag-selection preserves RenderedBlock and footnote jump skips fenced code blocks
  {
    const parent = document.createElement("div");
    parent.style.cssText = "width:600px;height:400px";
    document.body.append(parent);
    const text = "See note[^1].\n\n```md\n[^1]: fake inside fence\n```\n\n[^1]: real footnote.\n\nEnd";
    const editor = createEditor(parent, { text, mode: "live", host, onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus();
    view.dispatch({ selection: { anchor: text.length } });
    await until(() => !!parent.querySelector(".cm-rendered-fence") && !!parent.querySelector(".cm-footnote-ref"), "Live fence or footnote did not render");

    // Drag across rendered fence (> 4px) must NOT destroy widget
    const fence = parent.querySelector<HTMLElement>(".cm-rendered-fence")!;
    const rect = fence.getBoundingClientRect();
    fence.dispatchEvent(new MouseEvent("mousedown", { bubbles: true, cancelable: true, button: 0, clientX: rect.left + 10, clientY: rect.top + 10 }));
    fence.dispatchEvent(new MouseEvent("mouseup", { bubbles: true, cancelable: true, button: 0, clientX: rect.left + 60, clientY: rect.top + 10 }));
    fence.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, button: 0, clientX: rect.left + 60, clientY: rect.top + 10 }));
    await pause(30);
    assert(!!parent.querySelector(".cm-rendered-fence"), "Dragging inside RenderedBlock unexpectedly destroyed the widget");

    // Cmd+click on footnote jumps past the fenced code block to the real note
    const ref = parent.querySelector<HTMLElement>(".cm-footnote-ref")!;
    ref.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, metaKey: true }));
    assert(view.state.doc.lineAt(view.state.selection.main.head).text === "[^1]: real footnote.", "Footnote jump landed inside fenced code block");
    editor.destroy();
    parent.remove();

    // Live Preview image Alt+Click and data-live-image-view invoke host.onViewImage; editor.table("format") formats cleanly
    const imgParent = document.createElement("div");
    imgParent.style.cssText = "width:600px;height:400px";
    document.body.append(imgParent);
    const viewedImages: HTMLImageElement[] = [];
    const svgSrc = `data:image/svg+xml,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="80" height="40"><rect width="100%" height="100%" fill="#336699"/></svg>')}`;
    const liveImgHost = {
      baseUrl: () => null,
      openLink() {},
      renderFragment: async (md: string) => md.includes("![shot]")
        ? { html: `<p><img src="${svgSrc}" alt="shot"></p>`, urls: {} }
        : core.renderFragment(md, undefined),
      onViewImage: (image: HTMLImageElement) => { viewedImages.push(image); },
    };
    const tableAndImg = "![shot](shot.png)\n\n| A | Longer |\n|---|---:|\n| 1 | 2 |\n\nEnd";
    const liveEditor = createEditor(imgParent, { text: tableAndImg, mode: "live", host: liveImgHost, onChange() {}, onScroll() {}, onImages: async () => null });
    const liveView = EditorView.findFromDOM(imgParent.querySelector(".cm-editor")!)!;
    liveEditor.focus();
    liveView.dispatch({ selection: { anchor: tableAndImg.length } });
    await until(() => !!imgParent.querySelector("img.cm-image"), "Live image did not render");
    const liveImg = imgParent.querySelector<HTMLImageElement>("img.cm-image")!;
    liveImg.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, altKey: true }));
    assert(viewedImages.length === 1 && viewedImages[0] === liveImg, "Alt+Click on Live image did not call onViewImage");
    liveImg.setAttribute("data-live-image-view", "");
    liveImg.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true }));
    assert(viewedImages.length === 2 && viewedImages[1] === liveImg, "Click on data-live-image-view did not call onViewImage");

    liveView.dispatch({ selection: { anchor: tableAndImg.indexOf("| 1 |") + 2 } });
    liveEditor.focus();
    liveEditor.table("format");
    assert(liveEditor.getText().includes("| A   | Longer |\n| --- | -----: |\n| 1   | 2      |"), `editor.table("format") failed: ${liveEditor.getText()}`);
    liveEditor.destroy();
    imgParent.remove();
  }

  // 4. Zen Escape respects Vim insert mode, .cm-goto-line, and .footnote-preview
  {
    const commands: string[] = [];
    const chrome = createWindowChrome({ setChromeVisible() {}, command: cmd => commands.push(cmd) });
    chrome.configure({ ...DEFAULT_SETTINGS, zenMode: true });

    const parent = document.createElement("div");
    parent.style.cssText = "width:600px;height:300px";
    document.body.append(parent);
    const editor = createEditor(parent, { text: "hello world", mode: "source", vim: true, host, onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus();
    await until(() => view.scrollDOM.classList.contains("cm-vimMode"), "Vim did not attach");
    // Enter insert mode
    view.contentDOM.dispatchEvent(new KeyboardEvent("keydown", { key: "i", keyCode: 73, bubbles: true, cancelable: true }));
    await until(() => view.dom.dataset.vimMode === "insert", "Vim did not enter insert mode");
    view.contentDOM.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", keyCode: 27, bubbles: true, cancelable: true }));
    assert(commands.length === 0, "Zen intercepted Escape while Vim was in insert mode");

    // .footnote-preview blocks Zen Escape
    const tip = document.createElement("span");
    tip.className = "footnote-preview";
    tip.textContent = "Footnote";
    document.body.append(tip);
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
    assert(commands.length === 0, "Zen intercepted Escape while footnote preview was visible");
    tip.remove();

    // .cm-goto-line blocks Zen Escape
    editor.goToLine();
    await until(() => !!parent.querySelector(".cm-goto-line"), "Go to Line did not open");
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
    assert(commands.length === 0, "Zen intercepted Escape while Go to Line was visible");

    editor.destroy();
    parent.remove();
    chrome.configure({ ...DEFAULT_SETTINGS, zenMode: false });
  }

  // 5. Outline rail data-scrollable on short doc & data-instant on adjacent hover
  {
    const hostEl = document.createElement("div");
    hostEl.style.cssText = "position:relative;width:500px;height:400px";
    const scroller = document.createElement("div");
    scroller.className = "scroller";
    scroller.style.cssText = "width:100%;height:100%;overflow:auto";
    const content = document.createElement("div");
    const h1 = document.createElement("h1"); h1.textContent = "One";
    const h2 = document.createElement("h2"); h2.textContent = "Two";
    content.append(h1, h2);
    scroller.append(content);
    hostEl.append(scroller);
    document.body.append(hostEl);
    const railCtrl = createOutlineRail({
      host: hostEl, scroller, content,
      items: () => [{ key: "1", text: "One", level: 1, target: h1 }, { key: "2", text: "Two", level: 2, target: h2 }],
      offset: el => el.offsetTop,
      navigate() {},
    });
    await until(() => hostEl.querySelectorAll(".outline-strip").length === 2, "Short outline rail did not build");
    const rail = hostEl.querySelector<HTMLElement>(".outline-rail")!;
    assert(rail.dataset.scrollable === "false", `Expected short doc scrollable=false, got ${rail.dataset.scrollable}`);
    const strips = [...rail.querySelectorAll<HTMLButtonElement>(".outline-strip")];
    const tooltip = rail.querySelector<HTMLElement>(".outline-tooltip")!;
    strips[0]!.dispatchEvent(new PointerEvent("pointerenter", { bubbles: true }));
    assert(!tooltip.hidden && !tooltip.dataset.instant, "First tooltip hover should not be instant");
    strips[1]!.dispatchEvent(new PointerEvent("pointerenter", { bubbles: true }));
    assert(!tooltip.hidden && tooltip.dataset.instant === "true", "Adjacent strip hover did not mark tooltip data-instant");
    railCtrl.destroy();
    hostEl.remove();
  }

  // 6. revealReadMatch clears floating #findbar
  {
    const pane = document.createElement("div");
    pane.className = "document-pane";
    pane.style.cssText = "position:relative;width:500px;height:300px";
    const findbar = document.createElement("div");
    findbar.id = "findbar";
    findbar.style.cssText = "position:absolute;top:0;right:0;height:60px;width:200px";
    const scroller = document.createElement("div");
    scroller.className = "scroller";
    scroller.style.cssText = "width:100%;height:300px;overflow:auto";
    const scope = document.createElement("div");
    const topSpacer = document.createElement("div"); topSpacer.style.height = "100px";
    const p = document.createElement("p"); p.textContent = "target match";
    const bottomSpacer = document.createElement("div"); bottomSpacer.style.height = "800px";
    scope.append(topSpacer, p, bottomSpacer);
    scroller.append(scope);
    pane.append(findbar, scroller);
    document.body.append(pane);
    // Scroll so `p` sits right underneath #findbar (top ~ 20px, while findbar bottom is 60px)
    scroller.scrollTop = 80;
    const range = document.createRange();
    range.selectNodeContents(p.firstChild!);
    revealReadMatch(scope, range);
    assert(range.getBoundingClientRect().top >= findbar.getBoundingClientRect().bottom, "revealReadMatch left match hidden under #findbar");
    pane.remove();
  }

  return { lightbox: true, find: true, live: true, zen: true, outline: true, findbar: true };
}
Object.assign(globalThis, { CorpusBrowser: { runBatch } });
