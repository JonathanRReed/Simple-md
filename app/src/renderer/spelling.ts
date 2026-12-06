import { EditorState, type Range, type TransactionSpec } from "@codemirror/state";
import { isolateHistory } from "@codemirror/commands";
import { syntaxTree } from "@codemirror/language";
import { Decoration, type DecorationSet, EditorView, ViewPlugin, type ViewUpdate } from "@codemirror/view";

export function spellingReplacement(state: EditorState, range: { from: number; to: number }, word: string, replacement: string): TransactionSpec | null {
  if (state.readOnly || range.from < 0 || range.to > state.doc.length || state.sliceDoc(range.from, range.to) !== word || !replacement || /[\r\n]/.test(replacement)) return null;
  return { changes: { ...range, insert: replacement }, userEvent: "input.replace", annotations: isolateHistory.of("full") };
}

const unchecked = Decoration.mark({ attributes: { spellcheck: "false" } });
const uncheckedLine = Decoration.line({ attributes: { spellcheck: "false" } });

/**
 * Code, link addresses and HTML tags are not prose, so the spelling checker skips them.
 * The text itself is untouched: these are attributes on the editor's own elements.
 * Front matter lines and MDX syntax carry the same attribute from their own decorations.
 */
export function spellingExemptions(state: EditorState, ranges: readonly { from: number; to: number }[], tree = syntaxTree(state)): DecorationSet {
  const out: Range<Decoration>[] = [], doc = state.doc;
  let lastLine = -1;
  for (const { from, to } of ranges) tree.iterate({ from, to, enter(node) {
    switch (node.name) {
      case "FencedCode": case "CodeBlock":
        // Whole lines, so the fence and its language name are skipped too.
        for (let pos = doc.lineAt(Math.max(node.from, from)).from, end = Math.min(node.to, to); pos <= end;) {
          const line = doc.lineAt(pos);
          if (line.from > lastLine) { out.push(uncheckedLine.range(line.from)); lastLine = line.from; }
          pos = line.to + 1;
        }
        return false;
      case "InlineCode": case "URL": case "HTMLTag":
        if (node.to > node.from) out.push(unchecked.range(node.from, node.to));
        return false;
      case "HTMLBlock": {
        // The text between the tags of an HTML block is still prose.
        const start = Math.max(node.from, doc.lineAt(from).from), text = doc.sliceString(start, Math.min(node.to, doc.lineAt(to).to));
        for (const tag of text.matchAll(/<\/?[A-Za-z][^<>]*>?/g)) out.push(unchecked.range(start + tag.index, start + tag.index + tag[0].length));
        return false;
      }
    }
    return;
  } });
  return Decoration.set(out, true);
}

/** Only what is on screen is examined, and only when the text, the syntax tree or the viewport changes. */
export const spellingScope = ViewPlugin.fromClass(class {
  decorations: DecorationSet;
  constructor(view: EditorView) { this.decorations = spellingExemptions(view.state, view.visibleRanges); }
  update(update: ViewUpdate) {
    if (update.docChanged || update.viewportChanged || syntaxTree(update.startState) !== syntaxTree(update.state)) this.decorations = spellingExemptions(update.state, update.view.visibleRanges);
  }
}, { decorations: plugin => plugin.decorations });
