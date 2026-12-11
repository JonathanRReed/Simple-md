import { searchKeymap } from "@codemirror/search";
import { closeBracketsKeymap } from "@codemirror/autocomplete";
import { defaultKeymap, historyKeymap, indentWithTab, isolateHistory } from "@codemirror/commands";
import { deleteMarkupBackward, insertNewlineContinueMarkupCommand } from "@codemirror/lang-markdown";
import { syntaxTree } from "@codemirror/language";
import { EditorSelection, EditorState, Prec, type Transaction, type TransactionSpec } from "@codemirror/state";
import { EditorView, keymap } from "@codemirror/view";
import { isInMdxRange } from "./mdx-syntax.js";
import { metadataEnd } from "./metadata.js";
import type { SyntaxNode } from "@lezer/common";

// App navigation, formatting, pane layout and change navigation own these keys.
// Indentation remains on Tab/Shift-Tab and Mod-Alt-\; line movement remains Alt-Up/Down.
const appKeys = new Set(["Mod-i", "Mod-[", "Mod-]", "Shift-Mod-\\", "Mod-Alt-ArrowUp", "Mod-Alt-ArrowDown"]);
export const writingDefaultKeymap = defaultKeymap.filter(binding => !appKeys.has(binding.key ?? "") && !appKeys.has(binding.mac ?? "")).map(binding => binding.key === "Alt-ArrowLeft" || binding.key === "Alt-ArrowRight" ? { ...binding, key: undefined } : binding);

const menuSearchKeys = new Set(["Mod-f", "Mod-g", "Mod-Shift-g", "Mod-Alt-g"]);
export const writingKeymap = [
  ...closeBracketsKeymap, ...writingDefaultKeymap, ...historyKeymap,
  ...searchKeymap.filter(binding => !menuSearchKeys.has(binding.key ?? "")), indentWithTab,
];

/** Enter leaves a list from any empty item, including the second item of a two-item list. */
export const markdownEditingKeymap = Prec.high(keymap.of([
  { key: "Enter", run: (view) => continueMarkup(view) },
  { key: "Backspace", run: deleteMarkupBackward },
]));

function listItemAt(state: EditorState, lineNumber: number): SyntaxNode | null {
  const line = state.doc.line(lineNumber);
  let found: SyntaxNode | null = null;
  syntaxTree(state).iterate({ from: line.from, to: line.to, enter(ref) {
    if (found) return false;
    if (ref.name === "ListItem" && ref.from >= line.from) { found = ref.node; return false; }
  } });
  return found;
}
// Column where an item's own text starts: a child item must be indented at least this far.
function contentColumn(state: EditorState, item: SyntaxNode): number | null {
  const mark = item.getChild("ListMark");
  if (!mark) return null;
  const line = state.doc.lineAt(mark.from);
  const spaces = /^ */.exec(line.text.slice(mark.to - line.from))![0].length;
  return mark.to - line.from + (spaces >= 1 && spaces <= 4 && mark.to + spaces < line.to ? spaces : 1);
}
/**
 * Tab and Shift-Tab on a list item move the whole item one level, by the width the parent's marker needs.
 * Two spaces nest a bullet but leave "2." a sibling of "1.". Numbers are never rewritten.
 */
function shiftListItem(direction: 1 | -1) {
  return ({ state, dispatch }: { state: EditorState; dispatch(tr: Transaction): void }): boolean => {
    if (state.readOnly || state.selection.ranges.length !== 1) return false;
    const range = state.selection.main;
    const first = state.doc.lineAt(range.from), last = state.doc.lineAt(range.empty ? range.to : range.to - 1);
    const item = listItemAt(state, first.number);
    if (!item) return false;
    const column = item.from - first.from;
    if (/[^ >]/.test(first.text.slice(0, column))) return false;
    let amount: number;
    if (direction > 0) {
      let previous = item.prevSibling;
      while (previous?.name === "QuoteMark") previous = previous.prevSibling;
      const target = previous?.name === "ListItem" ? contentColumn(state, previous) : null;
      // Consume Tab on a first list item instead of falling through to insert literal spaces mid-sentence.
      if (target === null) return true;
      amount = target - column;
      if (amount <= 0) return true;
    } else {
      const parent = item.parent?.parent;
      if (parent?.name !== "ListItem") return false;
      amount = column - (parent.from - state.doc.lineAt(parent.from).from);
      if (first.text.slice(column - amount, column).trim()) return false;
      if (amount <= 0) return false;
    }
    // Move every line of the selected items, so their own continuation lines and children stay inside them.
    let end = state.doc.lineAt(item.to - 1).number;
    for (let n = first.number + 1; n <= last.number; n++) { const next = listItemAt(state, n); if (next) end = Math.max(end, state.doc.lineAt(next.to - 1).number); }
    const changes: { from: number; to?: number; insert?: string }[] = [];
    for (let n = first.number; n <= Math.max(end, last.number); n++) {
      const line = state.doc.line(n);
      if (direction > 0) {
        if (line.length >= column && !/[^ >]/.test(line.text.slice(0, column)) && line.text.trim()) changes.push({ from: line.from + column, insert: " ".repeat(amount) });
      } else if (line.length >= column && !line.text.slice(column - amount, column).trim()) changes.push({ from: line.from + column - amount, to: line.from + column });
    }
    if (!changes.length) return false;
    dispatch(state.update({ changes, userEvent: direction > 0 ? "input.indent" : "delete.dedent", scrollIntoView: true }));
    return true;
  };
}
export const indentListItem = shiftListItem(1), outdentListItem = shiftListItem(-1);
export const continueMarkup = insertNewlineContinueMarkupCommand({ nonTightLists: false });
export const listKeymap = Prec.high(keymap.of([
  { key: "Tab", run: indentListItem },
  { key: "Shift-Tab", run: outdentListItem },
]));

const wrapPairs: Record<string, string> = { "`": "`", "*": "*", "_": "_", "~": "~", "$": "$", "[": "]", "(": ")" };

/**
 * Typing a Markdown delimiter or bracket over a selection wraps it.
 * Only insertions, one undo step. With nothing selected the character is typed as usual.
 */
export function wrapSelection(state: EditorState, text: string): TransactionSpec | null {
  const close = text.length === 1 ? wrapPairs[text] : undefined;
  if (!close || state.readOnly || state.selection.ranges.every(range => range.empty)) return null;
  const frontmatter = metadataEnd(state);
  const tree = syntaxTree(state);
  // In code, metadata and JSX a typed character replaces the selection, as it does today.
  for (const range of state.selection.ranges) {
    if (range.empty) continue;
    if (range.from < frontmatter || isInMdxRange(state, range.from) || isInMdxRange(state, range.to - 1)) return null;
    for (let node: SyntaxNode | null = tree.resolveInner(range.from, 1); node; node = node.parent) {
      if (/^(?:FencedCode|CodeBlock|InlineCode|HTMLBlock|HTMLTag|CommentBlock|URL)$/.test(node.name)) return null;
    }
  }
  return {
    ...state.changeByRange(range => range.empty
      ? { changes: { from: range.from, insert: text }, range: EditorSelection.cursor(range.from + 1) }
      : { changes: [{ from: range.from, insert: text }, { from: range.to, insert: close }], range: EditorSelection.range(range.anchor + 1, range.head + 1) }),
    annotations: isolateHistory.of("full"), userEvent: "input.type", scrollIntoView: true,
  };
}
export const wrapSelectionInput = EditorView.inputHandler.of((view, _from, _to, text) => {
  if (view.composing) return false;
  const spec = wrapSelection(view.state, text);
  if (spec) view.dispatch(spec);
  return !!spec;
});

/**
 * MDX has no HTML comments: `<!-- -->` is a syntax error there. Comment commands in an MDX document
 * use a JSX expression comment. Code keeps the comment syntax of its own language.
 */
export function mdxCommentTokens(isMdx: () => boolean) {
  const tokens = [{ commentTokens: { block: { open: "{/*", close: "*/}" } } }];
  return Prec.highest(EditorState.languageData.of((state, pos) => {
    if (!isMdx()) return [];
    for (let node: SyntaxNode | null = syntaxTree(state).resolveInner(pos, 1); node; node = node.parent) {
      if (node.name === "FencedCode" || node.name === "CodeBlock") return [];
    }
    return tokens;
  }));
}
