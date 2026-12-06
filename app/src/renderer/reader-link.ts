import { syntaxTree } from "@codemirror/language";
import type { SyntaxNode } from "@lezer/common";
import { EditorView } from "@codemirror/view";
import { referenceDestination } from "./reference-context.js";

/** Use the Live editor's parsed link when its source is exposed under the caret. */
export function liveLinkAtCaret(element: HTMLElement): string | null {
  const view = EditorView.findFromDOM(element);
  if (!view) return null;
  const { state } = view;
  const tree = syntaxTree(state);
  const head = state.selection.main.head;
  for (const side of [-1, 1] as const) {
    for (let node: SyntaxNode | null = tree.resolveInner(head, side); node; node = node.parent) {
      if (node.name !== "Link") continue;
      const url = node.getChild("URL");
      if (url) return state.sliceDoc(url.from, url.to).replace(/^<(.+)>$/, "$1");
      const markers = node.getChildren("LinkMark");
      if (markers.length !== 2) return null;
      const reference = node.getChild("LinkLabel");
      const label = reference && reference.to - reference.from > 2
        ? state.sliceDoc(reference.from + 1, reference.to - 1)
        : state.sliceDoc(markers[0]!.to, markers[1]!.from);
      return referenceDestination(state, tree, label);
    }
  }
  return null;
}
