import { ensureSyntaxTree } from "@codemirror/language";
import type { EditorState, TransactionSpec } from "@codemirror/state";
import { getMdxRanges } from "./mdx-syntax.js";

/** URL wrapping is a prose edit, never an edit to code or metadata. */
export function canPasteLink(state: EditorState): boolean {
  const { from, to, empty } = state.selection.main;
  if (empty || state.readOnly) return false;
  const frontmatter = /^---[ \t]*\n[\s\S]*?\n---[ \t]*(?:\n|$)/.exec(state.doc.toString());
  if (frontmatter && from < frontmatter[0].length) return false;
  if (getMdxRanges(state).some(range => range.start < to && range.end > from)) return false;
  const tree = ensureSyntaxTree(state, to, 50);
  if (!tree) return false;
  let plain = true;
  tree.iterate({ from, to, enter(node) {
    if (node.from > from || /code|horizontalrule|html|link|comment|processing|escape|entity|image|mark|url/i.test(node.name)) plain = false;
  }, leave(node) { if (node.to < to) plain = false; } });
  return plain;
}

/**
 * Offsets in a link label where a backslash is needed: before a bracket with no partner, and at the end
 * when the label would otherwise escape its own closing bracket. Balanced brackets, escaped brackets and
 * brackets inside code spans are left alone, so most labels need nothing.
 */
export function labelEscapes(label: string): number[] {
  const open: number[] = [], escapes: number[] = [];
  let at = 0;
  while (at < label.length) {
    const char = label[at]!;
    if (char === "\\") {
      if (at === label.length - 1) escapes.push(label.length);
      at += 2; continue;
    }
    if (char === "`") {
      const run = /^`+/.exec(label.slice(at))![0].length;
      let close = at + run;
      for (;;) {
        close = label.indexOf("`".repeat(run), close);
        if (close < 0 || label[close + run] !== "`" && label[close - 1] !== "`") break;
        while (label[close] === "`") close++;
      }
      at = close < 0 ? at + run : close + run; continue;
    }
    if (char === "[") open.push(at);
    else if (char === "]" && open.pop() === undefined) escapes.push(at);
    at++;
  }
  return [...escapes, ...open].sort((a, b) => a - b);
}

/** A link destination that means exactly `url`, whatever punctuation it holds. */
export function linkDestination(url: string): string {
  // A backslash before punctuation is an escape, and a complete entity is decoded. Neither is part of a pasted URL.
  const literal = url.replace(/\\/g, "\\\\").replace(/&(?=(?:#\d{1,7}|#[xX][0-9a-fA-F]{1,6}|[a-zA-Z][a-zA-Z0-9]{1,31});)/g, "\\&");
  let depth = 0, balanced = true;
  for (const char of literal) {
    if (char === "(") depth++;
    else if (char === ")" && --depth < 0) { balanced = false; break; }
  }
  if (balanced && depth === 0) return literal;
  // Angle brackets keep the URL readable. They cannot hold "<" or ">", so those URLs escape each parenthesis.
  return /[<>]/.test(literal) ? literal.replace(/[()]/g, "\\$&") : `<${literal}>`;
}

/** Wrap the selection as the label of a link to a pasted URL. Only insertions, so the label keeps its bytes. */
export function pasteLink(state: EditorState, text: string): TransactionSpec | null {
  if (!/^https?:\/\/\S+$/.test(text) || !canPasteLink(state)) return null;
  const { from, to } = state.selection.main;
  const close = `](${linkDestination(text)})`;
  const escapes = labelEscapes(state.sliceDoc(from, to));
  return {
    changes: [{ from, insert: "[" }, ...escapes.filter(at => at < to - from).map(at => ({ from: from + at, insert: "\\" })), { from: to, insert: (escapes.includes(to - from) ? "\\" : "") + close }],
    userEvent: "input.paste",
  };
}
