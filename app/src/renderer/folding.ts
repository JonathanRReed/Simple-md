import { codeFolding, foldEffect, syntaxTree, unfoldCode, unfoldAll, ensureSyntaxTree } from "@codemirror/language";
import type { EditorView } from "@codemirror/view";
import type { SyntaxNode } from "@lezer/common";
import { metadataFold } from "./metadata.js";

// Fold commands read the same metadata boundary as every other editor surface.
const frontmatter = metadataFold;
export const writingFolding = codeFolding();
export type FoldCommand = "fold" | "unfold" | "fold-all" | "unfold-all";

interface HeadingEntry {
  from: number;
  to: number;
  level: number;
  quote: { from: number; to: number } | null;
}

function enclosingBlockquote(node: SyntaxNode | null): { from: number; to: number } | null {
  for (let current = node; current; current = current.parent) {
    if (current.name === "Blockquote") return { from: current.from, to: current.to };
  }
  return null;
}

function collectHeadings(view: EditorView, fm: { from: number; to: number } | null): HeadingEntry[] {
  const headings: HeadingEntry[] = [];
  syntaxTree(view.state).iterate({ enter(ref) {
    const match = /^(?:ATX|Setext)Heading(\d)$/.exec(ref.name);
    if (match && (!fm || ref.from > fm.to)) {
      headings.push({ from: ref.from, to: ref.to, level: Number(match[1]), quote: enclosingBlockquote(ref.node.parent) });
    }
  } });
  return headings;
}

function headingFoldRange(view: EditorView, headings: readonly HeadingEntry[], index: number): { from: number; to: number } | null {
  const heading = headings[index]!;
  const from = view.state.doc.lineAt(heading.to).to;
  const bound = heading.quote ? heading.quote.to : view.state.doc.length;
  let end = bound;
  let hitNext = false;
  for (let next = index + 1; next < headings.length; next++) {
    const candidate = headings[next]!;
    if (candidate.from >= bound) break;
    const sameContainer = heading.quote ? candidate.quote?.from === heading.quote.from : candidate.quote === null;
    if (sameContainer && candidate.level <= heading.level) {
      end = candidate.from;
      hitNext = true;
      break;
    }
  }
  const to = hitNext ? Math.max(from, end - 1) : end;
  return to > from ? { from, to } : null;
}

export function runFold(view: EditorView, command: FoldCommand): void {
  if (command === "unfold-all") { unfoldAll(view); return; }
  ensureSyntaxTree(view.state, view.state.doc.length, 100);
  if (command === "fold-all") {
    const effects = [];
    const fm = frontmatter(view.state);
    let coveredEnd = -1;
    if (fm) {
      effects.push(foldEffect.of(fm));
      coveredEnd = fm.to;
    }
    const headings = collectHeadings(view, fm);
    for (let i = 0; i < headings.length; i++) {
      const heading = headings[i]!;
      if (heading.from <= coveredEnd) continue;
      const range = headingFoldRange(view, headings, i);
      if (range) {
        effects.push(foldEffect.of(range));
        coveredEnd = Math.max(coveredEnd, range.to);
      }
    }
    view.dispatch({ effects }); return;
  }
  const head = view.state.selection.main.head;
  const fm = frontmatter(view.state);
  const inner = syntaxTree(view.state).resolveInner(head, head === view.state.doc.length ? -1 : 1);
  let node = inner;
  while (node.parent && !/^(?:FencedCode|ATXHeading\d|SetextHeading\d)$/.test(node.name)) node = node.parent;
  if (command === "unfold") {
    // unfoldCode expects the cursor on the opening line; folded selections normally sit there.
    unfoldCode(view); return;
  }
  if (fm && head <= fm.to) { view.dispatch({ effects: foldEffect.of(fm), selection: { anchor: fm.from } }); return; }
  if (/^FencedCode$/.test(node.name)) {
    const from = view.state.doc.lineAt(node.from).to;
    view.dispatch({ effects: foldEffect.of({ from, to: node.to }), selection: { anchor: from } }); return;
  }
  const headings = collectHeadings(view, fm);
  const headQuote = enclosingBlockquote(inner);
  let targetIndex = -1;
  if (headQuote) {
    for (let i = headings.length - 1; i >= 0; i--) {
      const item = headings[i]!;
      if (item.from <= head && item.quote?.from === headQuote.from) { targetIndex = i; break; }
    }
  }
  if (targetIndex < 0) {
    for (let i = headings.length - 1; i >= 0; i--) {
      const item = headings[i]!;
      if (item.from <= head && item.quote === null) { targetIndex = i; break; }
    }
  }
  if (targetIndex >= 0) {
    const range = headingFoldRange(view, headings, targetIndex);
    if (range) view.dispatch({ effects: foldEffect.of(range), selection: { anchor: range.from } });
  }
}
