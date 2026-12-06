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
  return results;
}
Object.assign(globalThis, { CorpusBrowser: { runBatch } });
