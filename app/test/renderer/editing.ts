import { EditorView } from "@codemirror/view";
import { createEditor } from "../../src/renderer/editor";
import { createRenderCore } from "../../src/shared/render-core";
import { DEFAULT_SETTINGS } from "../../src/shared/types";
import { applyDocumentStyle } from "../../src/renderer/document-style";

function assert(value: unknown, message: string): asserts value { if (!value) throw new Error(message); }
const pause = (ms = 20) => new Promise(resolve => setTimeout(resolve, ms));
async function until(predicate: () => boolean, message: string) {
  for (let i = 0; i < 250; i++) { if (predicate()) return; await pause(); }
  throw new Error(message);
}
function key(view: EditorView, name: string, init: KeyboardEventInit = {}): void {
  const codes: Record<string, number> = { Enter: 13, Backspace: 8, Tab: 9, Escape: 27 };
  const keyCode = codes[name] ?? name.toUpperCase().charCodeAt(0);
  view.contentDOM.dispatchEvent(new KeyboardEvent("keydown", { key: name, keyCode, which: keyCode, bubbles: true, cancelable: true, ...init } as KeyboardEventInit));
}

export async function runBatch(input: { html: string; css: string }) {
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  document.body.dataset.platform = "darwin";
  const style = document.createElement("style"); style.textContent = input.css; document.head.append(style);
  applyDocumentStyle({ ...DEFAULT_SETTINGS, uiMotion: "off" });
  const core = createRenderCore();
  const host = { baseUrl: () => null, openLink() {}, renderFragment: (text: string) => core.renderFragment(text, undefined) };
  const mount = () => { const parent = document.createElement("div"); parent.style.cssText = "width:600px;height:480px"; document.body.append(parent); return parent; };
  const results: Record<string, unknown> = {};

  // Block commands load their parser on first use. This is the first block command in this page:
  // it applies once the parser is there, to the document as it is by then, and later ones run at once.
  {
    const parent = mount();
    const editor = createEditor(parent, { text: "Title line\n\nBody", mode: "source", host, onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus(); view.dispatch({ selection: { anchor: 3 } });
    editor.block("heading-2");
    const waited = editor.getText() === "Title line\n\nBody";
    view.dispatch({ changes: { from: view.state.doc.length, insert: " typed" } });
    await until(() => editor.getText().startsWith("## "), "The first block command never ran");
    const first = editor.getText();
    editor.block("heading-2");
    const second = editor.getText();
    editor.undo(); editor.undo();
    results.lazyBlock = { waited, first, second, undone: editor.getText() === "Title line\n\nBody typed" };
    editor.destroy(); parent.remove();
  }

  {
    const parent = mount(), text = "import Example from './example'\n\nTitle";
    let finish: (result: { ranges: [] }) => void = () => { throw new Error("MDX parse did not start"); };
    const editor = createEditor(parent, { text, filename: "example.mdx", mode: "source", host,
      parseMdx: () => new Promise(resolve => { finish = resolve; }), onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus();
    view.dispatch({ selection: { anchor: text.indexOf("Title") } });
    editor.block("heading-2");
    view.dispatch({ changes: { from: view.state.doc.length, insert: " edited" } });
    finish({ ranges: [] });
    await pause();
    assert(editor.getText() === text + " edited", "A late MDX block command edited a newer revision");
    editor.block("heading-2");
    finish({ ranges: [] });
    await until(() => editor.getText().includes("## Title edited"), "The command did not run on the current MDX");
    editor.destroy(); parent.remove();
  }

  // Vim: normal-mode keys are motions, and insert mode still reaches the Markdown keymap.
  {
    const parent = mount();
    const text = "- one\n- two\n\nplain line\nlast line";
    const editor = createEditor(parent, { text, mode: "source", vim: true, host, onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus();
    await until(() => view.scrollDOM.classList.contains("cm-vimMode"), "Vim did not attach");
    const at = text.indexOf("plain") + 2;
    const normal: Record<string, boolean> = {};
    for (const [name, init] of [["Enter", {}], ["Backspace", {}], ["Tab", {}], ["d", { ctrlKey: true }], ["o", { ctrlKey: true }], ["k", { ctrlKey: true }], ["h", { ctrlKey: true }], ["t", { ctrlKey: true }]] satisfies [string, KeyboardEventInit][]) {
      view.dispatch({ selection: { anchor: at } });
      key(view, name, init);
      normal[(init.ctrlKey ? "Ctrl-" : "") + name] = editor.getText() === text;
      if (editor.getText() !== text) view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: text } });
    }
    view.dispatch({ selection: { anchor: at } });
    key(view, "Enter");
    const enterMoved = view.state.doc.lineAt(view.state.selection.main.head).number === view.state.doc.lineAt(at).number + 1;
    // Insert mode: Enter at the end of a list item continues the list.
    view.dispatch({ selection: { anchor: text.indexOf("two") + 3 } });
    key(view, "a");
    await until(() => !view.scrollDOM.classList.contains("cm-vimMode"), "Vim did not enter insert mode");
    key(view, "Enter");
    const insertContinues = editor.getText() === "- one\n- two\n- \n\nplain line\nlast line";
    key(view, "Escape");
    await until(() => view.scrollDOM.classList.contains("cm-vimMode"), "Vim did not return to normal mode");
    results.vim = { normal, enterMoved, insertContinues };
    editor.destroy(); parent.remove();
  }

  // List keys through the real keymap: Enter leaves a two-item list, Tab nests an ordered item, Tab in a table still moves cells.
  {
    const parent = mount();
    const editor = createEditor(parent, { text: "- a\n- ", mode: "source", host, onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus();
    const type = async (text: string, anchor: number, name: string, init: KeyboardEventInit = {}) => {
      editor.setText(text); view.dispatch({ selection: { anchor } }); await pause(40);
      key(view, name, init); return editor.getText();
    };
    results.lists = {
      enter: await type("- a\n- ", 6, "Enter"),
      tab: await type("1. a\r\n2. b\r\n", 8, "Tab"),
      shiftTab: await type("1. a\n   2. b\n", 9, "Tab", { shiftKey: true }),
      plainTab: await type("plain", 2, "Tab"),
      tableTab: await type("| a | b |\n| - | - |\n| c | d |", 24, "Tab") === "| a | b |\n| - | - |\n| c | d |" && view.state.sliceDoc(view.state.selection.main.head, view.state.selection.main.head + 1) === "d",
    };
    editor.destroy(); parent.remove();
  }

  // Typed input reaches the wrap handler the way CodeMirror delivers it, and plain typing is not intercepted.
  {
    const parent = mount();
    const editor = createEditor(parent, { text: "a word b", mode: "live", host, onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus();
    const input = (text: string) => {
      const { from, to } = view.state.selection.main;
      return view.state.facet(EditorView.inputHandler).some(handler => handler(view, from, to, text, () => view.state.update({ changes: { from, to, insert: text } })));
    };
    view.dispatch({ selection: { anchor: 2, head: 6 } });
    const wrapped = input("*") && input("*") && editor.getText() === "a **word** b";
    editor.undo(); editor.undo();
    const undone = editor.getText() === "a word b";
    view.dispatch({ selection: { anchor: 3 } });
    const plain = ["*", "`", "_", "~", "$"].every(char => !input(char)) && editor.getText() === "a word b";
    results.wrap = { wrapped, undone, plain };
    editor.destroy(); parent.remove();
  }

  // Live fidelity in the real view: code inside a link label, a bare URL that opens, a footnote that jumps, code styling.
  {
    const parent = mount();
    const opened: string[] = [];
    const text = "See [`code`](https://x.test), https://y.test/a and a note[^1].\n\n    indented\n\n" + "Filler.\n\n".repeat(30) + "[^1]: The note.\n\nEnd";
    const editor = createEditor(parent, { text, mode: "live", host: { ...host, openLink: href => opened.push(href) }, onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus(); view.dispatch({ selection: { anchor: text.indexOf("Filler") } });
    // CodeMirror does not define which of two marks on the same range is the outer element.
    await until(() => !!parent.querySelector(".cm-link .cm-inline-code, .cm-inline-code .cm-link"), "Code inside a link label was not styled");
    const labelText = view.contentDOM.querySelector(".cm-line")!.textContent!.startsWith("See code, https://y.test/a and a note[^1].");
    const indentedCode = !!parent.querySelector(".cm-line.cm-codeblock");
    const bare = [...parent.querySelectorAll<HTMLElement>(".cm-link")].find(link => link.dataset.href === "https://y.test/a");
    assert(bare, "The bare URL is not a link");
    bare.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, metaKey: true }));
    const note = parent.querySelector<HTMLElement>(".cm-footnote-ref");
    assert(note, "The footnote reference is not marked");
    note.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, metaKey: true }));
    results.fidelity = {
      labelText,
      opened,
      jumped: view.state.doc.lineAt(view.state.selection.main.head).text === "[^1]: The note.",
      indentedCode,
      source: editor.getText() === text,
    };
    editor.destroy(); parent.remove();
  }

  {
    const parent = mount();
    const opened: string[] = [];
    const url = "https://example.test/?q=1&copy;2";
    const editor = createEditor(parent, { text: "Build notes\n\nTail", mode: "live", host: { ...host, openLink: href => opened.push(href) }, onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus();
    view.dispatch({ selection: { anchor: 0, head: "Build notes".length } });
    const clipboardData = new DataTransfer();
    clipboardData.setData("text/plain", url);
    view.contentDOM.dispatchEvent(new ClipboardEvent("paste", { clipboardData, bubbles: true, cancelable: true }));
    view.dispatch({ selection: { anchor: view.state.doc.length } });
    await until(() => !!parent.querySelector(".cm-link"), "The pasted link was not rendered");
    parent.querySelector(".cm-link")!.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, metaKey: true }));
    await until(() => opened.length > 0, "The pasted link did not open");
    results.pastedHref = opened[0];
    editor.destroy(); parent.remove();
  }

  // Spelling: the checker's scope in the real DOM, in Source and in Live.
  for (const mode of ["source", "live"] as const) {
    const parent = mount();
    const text = "---\ntitel: Front\n---\n\nProse with a mispeling and `cod spn` and https://exampel.test/pth here.\n\n```js\nconst mispeled = 1\n```\n\nLast prose line.\n";
    const editor = createEditor(parent, { text, mode, host, onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus(); view.dispatch({ selection: { anchor: text.length } });
    await until(() => !!parent.querySelector('.cm-line [spellcheck="false"]'), "No spelling exemptions were drawn");
    // Whether the checker reads a word: it must be editable text, and the nearest element that sets spellcheck decides.
    // A fence that Live has rendered is a widget that is not editable, so the checker never sees it.
    const checked = (needle: string) => {
      const walker = document.createTreeWalker(view.contentDOM, NodeFilter.SHOW_TEXT);
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        const element = node.parentElement!;
        if (!node.textContent!.includes(needle) || element.closest('[contenteditable="false"]')) continue;
        return element.closest("[spellcheck]")!.getAttribute("spellcheck") === "true";
      }
      return false;
    };
    results[`spelling-${mode}`] = { prose: checked("mispeling"), last: checked("Last prose"), frontmatter: checked("titel"), code: checked("cod spn"), url: checked("exampel"), fence: checked("mispeled"), source: editor.getText() === text };
    editor.destroy(); parent.remove();
  }

  // A click on a line of a rendered code block puts the caret on that line and leaves the line where it was.
  {
    const parent = mount();
    const code = Array.from({ length: 60 }, (_, i) => `const line${i} = ${i};`).join("\n");
    const text = "Intro.\n\n" + "Filler paragraph.\n\n".repeat(12) + "```js\n" + code + "\n```\n\n" + "Filler paragraph.\n\n".repeat(30) + "End";
    const editor = createEditor(parent, { text, mode: "live", host, onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus();
    await until(() => (parent.querySelector(".cm-rendered-fence code")?.textContent ?? "").includes("line59"), "The code block was not rendered");
    const measure = () => new Promise<void>(resolve => view.requestMeasure({ read() {}, write: () => resolve() }));
    await measure();
    const rendered = parent.querySelector<HTMLElement>(".cm-rendered-fence code")!;
    const walker = document.createTreeWalker(rendered, NodeFilter.SHOW_TEXT);
    let target: Text | null = null, offset = 0;
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const at = node.textContent!.indexOf("line40");
      if (at >= 0) { target = node as Text; offset = at; break; }
    }
    assert(target, "Line 40 is not in the rendered code");
    const range = document.createRange(); range.setStart(target, offset + 2); range.setEnd(target, offset + 3);
    // Bring the actual glyph into view, then wait for CodeMirror to measure the new viewport.
    view.scrollDOM.scrollTop += range.getBoundingClientRect().top - view.scrollDOM.getBoundingClientRect().top - view.scrollDOM.clientHeight / 2;
    await measure();
    const box = range.getBoundingClientRect();
    const init = { bubbles: true, cancelable: true, clientX: box.left + box.width / 4, clientY: box.top + box.height / 2, button: 0 };
    const hit = document.elementFromPoint(init.clientX, init.clientY);
    assert(box.width > 0 && box.height > 0 && hit && rendered.contains(hit), "The clicked glyph was not in the visible code block");
    hit.dispatchEvent(new MouseEvent("mousedown", init));
    hit.dispatchEvent(new MouseEvent("mouseup", init));
    hit.dispatchEvent(new MouseEvent("click", init));
    await measure();
    const head = view.state.selection.main.head, line = view.state.doc.lineAt(head);
    const caret = view.coordsAtPos(head);
    results.codeClick = {
      line: line.text,
      column: head - line.from === "const line40".indexOf("ne40"),
      // The clicked line is still under the pointer, within a few pixels. Source lines and rendered lines
      // differ in height, so the scroll offset itself is free to change.
      stayed: caret ? Math.abs(caret.top - box.top) <= 6 : null,
      source: editor.getText() === text,
    };
    editor.destroy(); parent.remove();
  }

  // An image stays on screen while the caret is in its source and while the source is typed in.
  {
    const parent = mount();
    const picture = (color: string) => { const canvas = document.createElement("canvas"); canvas.width = 200; canvas.height = 120; const context = canvas.getContext("2d")!; context.fillStyle = color; context.fillRect(0, 0, 200, 120); return canvas.toDataURL(); };
    const pictures: Record<string, string> = { "one.png": picture("#c33"), "two.png": picture("#36c") };
    // The address decides the picture. An unknown file gets an address that cannot load.
    const imageHost = { ...host, renderFragment: async (text: string) => {
      const match = /!\[([^\]]*)\]\(([^)\s]*)\)/.exec(text);
      return { html: match ? `<p><img src="${pictures[match[2]!] ?? "data:image/png;base64,AAAA"}" alt="${match[1]}"></p>` : "", urls: {} };
    } };
    let text = "Intro.\n\n![alt](one.png)\n\nAfter paragraph.\n\nEnd";
    const editor = createEditor(parent, { text, mode: "live", host: imageHost, onChange(next) { text = next; }, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    editor.focus(); view.dispatch({ selection: { anchor: text.length } });
    const img = () => parent.querySelector<HTMLImageElement>("img.cm-image");
    await until(() => !!img()?.naturalHeight, "The image did not load");
    const first = img()!;
    const afterTop = () => view.coordsAtPos(view.state.doc.toString().indexOf("After"))!.top;
    const settled = async () => { await pause(60); await new Promise(resolve => requestAnimationFrame(resolve)); };
    await settled();
    const top = afterTop();
    // Every check: the same picture element is on screen, loaded, and the paragraph below is where it was.
    const steady = () => img() === first && first.isConnected && first.naturalHeight > 0 && Math.abs(afterTop() - top) <= 2;
    const steps: Record<string, boolean> = {};
    view.dispatch({ selection: { anchor: text.indexOf("alt") + 1 } });
    await settled();
    steps.enter = steady() && view.contentDOM.textContent!.includes("![alt](one.png)");
    view.dispatch({ changes: { from: text.indexOf("alt") + 3, insert: "s" }, userEvent: "input.type" });
    await until(() => first.alt === "alts", "The alt text was not updated").catch(() => undefined);
    steps.alt = steady() && first.alt === "alts";
    // A half-typed address does not load. The picture that was there stays.
    view.dispatch({ changes: { from: text.indexOf("one.png"), to: text.indexOf("one.png") + 3, insert: "tw" }, userEvent: "input.type" });
    await settled(); await settled();
    steps.typing = steady() && first.src === pictures["one.png"];
    view.dispatch({ changes: { from: text.indexOf("tw.png") + 2, insert: "o" }, userEvent: "input.type" });
    await until(() => img()?.src === pictures["two.png"], "The new picture did not replace the old one").catch(() => undefined);
    await settled();
    steps.replaced = img()?.src === pictures["two.png"] && img()!.naturalHeight > 0 && Math.abs(afterTop() - top) <= 2;
    // Leave with a good address: the picture is still there. Leave with a bad one: it is reported as missing.
    view.dispatch({ selection: { anchor: text.length } });
    await settled();
    steps.leave = img()?.src === pictures["two.png"] && !view.contentDOM.textContent!.includes("two.png");
    view.dispatch({ selection: { anchor: text.indexOf("two.png") } });
    await settled();
    view.dispatch({ changes: { from: text.indexOf("two.png"), insert: "x" }, userEvent: "input.type" });
    await settled();
    steps.badWhileEditing = img()?.src === pictures["two.png"] && Math.abs(afterTop() - top) <= 2;
    view.dispatch({ selection: { anchor: text.length } });
    await until(() => !!parent.querySelector(".cm-image-missing"), "A missing image was not reported after the caret left").catch(() => undefined);
    steps.badAfterLeaving = !img() && parent.querySelector(".cm-image-missing")?.textContent === "alts";
    results.imageEditing = { ...steps, source: text === "Intro.\n\n![alts](xtwo.png)\n\nAfter paragraph.\n\nEnd" };
    editor.destroy(); parent.remove();
  }

  // The first frame of Live is already Live: on a tab that comes back scrolled deep into a document,
  // and when Live is switched on from Source. Checked before any animation frame can run.
  {
    const parent = mount();
    const text = Array.from({ length: 900 }, (_, i) => `## Section ${i}\n\nSome **bold** text and a [link](https://x.test/${i}) here.\n\n`).join("");
    const options = { text, host, onChange() {}, onScroll() {}, onImages: async () => null };
    const drawn = (view: EditorView) => [...view.contentDOM.querySelectorAll(".cm-line")].filter(line => line.textContent);
    // Lines that still show Markdown markers. The caret is on the first line of the document, which CodeMirror
    // keeps drawn and Live shows as source, so that one line does not count.
    const raw = (view: EditorView) => drawn(view).filter(line => line.textContent !== "## Section 0" && /\*\*|^## |\]\(/.test(line.textContent!)).length;
    const target = text.indexOf("## Section 600");
    let editor = createEditor(parent, { ...options, mode: "live" });
    let view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    view.dispatch({ effects: EditorView.scrollIntoView(target, { y: "start" }) });
    await until(() => view.viewport.from > 20_000 && view.viewport.from < target && drawn(view).length > 5 && raw(view) === 0, "Live did not settle after scrolling");
    const snapshot = editor.snapshot();
    editor.destroy();
    editor = createEditor(parent, { ...options, mode: "live", snapshot });
    view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    // A new view starts at the top and moves to its restored position in its first measure. Each callback
    // here runs after CodeMirror's in the same frame, so it sees what that frame paints.
    const frame = () => new Promise(resolve => requestAnimationFrame(resolve));
    const tabReturn = { deep: false, lines: false, raw: -1, later: -1 };
    for (let i = 0; i < 30 && !tabReturn.deep; i++) {
      await frame();
      if (view.viewport.from > 20_000 && view.viewport.to > target) Object.assign(tabReturn, { deep: true, lines: drawn(view).length > 5, raw: raw(view) });
    }
    for (let i = 0; i < 3; i++) { await frame(); tabReturn.later = Math.max(tabReturn.later, raw(view)); }
    editor.destroy();

    editor = createEditor(parent, { ...options, mode: "source" });
    view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    view.dispatch({ effects: EditorView.scrollIntoView(target, { y: "start" }) });
    await until(() => view.viewport.from > 20_000 && view.viewport.from < target && raw(view) > 5, "Source did not scroll");
    editor.setMode("live");
    const modeSwitch = { deep: view.viewport.from > 20_000, lines: drawn(view).length > 5, raw: raw(view), later: -1 };
    for (let i = 0; i < 3; i++) { await frame(); modeSwitch.later = Math.max(modeSwitch.later, raw(view)); }
    results.liveFirstFrame = { tabReturn, modeSwitch };
    editor.destroy(); parent.remove();
  }

  // Source layout settings. Defaults are today's layout: wrapped lines and no gutter, in every mode.
  {
    const stage = document.querySelector<HTMLElement>("#stage")!;
    stage.dataset.panes = "1";
    const parent = mount();
    stage.append(parent);
    const long = "A long line of source text that has to wrap in a 600 pixel editor. ".repeat(6).trim();
    const text = `# Title\n\n${long}\n\nShort line.\n`;
    const editor = createEditor(parent, { text, mode: "source", host, onChange() {}, onScroll() {}, onImages: async () => null });
    const view = EditorView.findFromDOM(parent.querySelector(".cm-editor")!)!;
    const frame = () => new Promise(resolve => requestAnimationFrame(resolve));
    const look = async () => {
      await frame(); await frame();
      const lines = [...view.contentDOM.querySelectorAll<HTMLElement>(".cm-line")];
      const short = lines.find(line => line.textContent === "Short line.")!, wide = lines.find(line => line.textContent === long)!;
      return {
        wrapped: wide.getBoundingClientRect().height > short.getBoundingClientRect().height * 1.5,
        sideways: view.scrollDOM.scrollWidth > view.scrollDOM.clientWidth + 1,
        numbers: [...view.dom.querySelectorAll(".cm-lineNumbers .cm-gutterElement")].map(element => element.textContent).filter(label => /^[1-5]$/.test(label ?? "")).join(""),
        // The numbers touch the text column, however wide the editor is.
        beside: view.dom.querySelector(".cm-gutters") ? Math.abs(view.contentDOM.getBoundingClientRect().left - view.dom.querySelector(".cm-gutters")!.getBoundingClientRect().right) <= 4 : null,
      };
    };
    const layout: Record<string, unknown> = {};
    layout.defaults = await look();
    editor.setSourceLayout(true, true); layout.numbers = await look();
    editor.setSourceLayout(false, true); layout.unwrapped = await look();
    editor.setMode("live"); layout.live = await look();
    editor.setMode("split"); layout.split = await look();
    editor.setSourceLayout(true, false); layout.restored = await look();
    // outlineOffset clamps out-of-range positions past EOF without throwing RangeError.
    const clampedOffset = editor.outlineOffset((view.state.doc.length + 500) as Parameters<typeof editor.outlineOffset>[0]);
    assert(Number.isFinite(clampedOffset), "outlineOffset failed to clamp position past EOF");
    results.sourceLayout = { ...layout, source: editor.getText() === text };
    editor.destroy(); parent.remove();
  }
  return results;
}
Object.assign(globalThis, { CorpusBrowser: { runBatch } });
