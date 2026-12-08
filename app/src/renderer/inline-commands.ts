import { ensureSyntaxTree, syntaxTree } from "@codemirror/language";
import { Annotation, ChangeSet, EditorSelection, StateField, type ChangeSpec, type EditorState, type TransactionSpec } from "@codemirror/state";
import { isolateHistory } from "@codemirror/commands";
import type { Tree, SyntaxNode } from "@lezer/common";
import type { DelimiterType, MarkdownConfig } from "@lezer/markdown";
import { labelEscapes } from "./paste-context.js";

export type FormatKind = "bold" | "italic" | "code" | "strike" | "link";
const marks: Record<Exclude<FormatKind, "link">, string> = { bold: "**", italic: "*", code: "`", strike: "~~" };
const styles = { bold: "StrongEmphasis", italic: "Emphasis", strike: "Strikethrough" };
const punctuation = /[\p{P}\p{S}]/u;

const singleTilde: DelimiterType = { resolve: "Strikethrough", mark: "StrikethroughMark" };
const doubleTilde: DelimiterType = { resolve: "Strikethrough", mark: "StrikethroughMark" };
export const githubStrikethrough: MarkdownConfig = {
  remove: ["Subscript"],
  parseInline: [{
    name: "Strikethrough",
    parse(cx, next, pos) {
      if (next !== 126) return -1;
      let end = pos + 1;
      while (cx.char(end) === 126) end++;
      if (end - pos > 2) return end;
      const before = cx.slice(pos - 1, pos), after = cx.slice(end, end + 1);
      const spaceBefore = /\s|^$/.test(before), spaceAfter = /\s|^$/.test(after);
      const punctBefore = punctuation.test(before), punctAfter = punctuation.test(after);
      return cx.addDelimiter(end - pos === 1 ? singleTilde : doubleTilde, pos, end,
        !spaceAfter && (!punctAfter || spaceBefore || punctBefore),
        !spaceBefore && (!punctBefore || spaceAfter || punctAfter));
    },
  }],
};

interface InlinePlaceholders { mark: string; positions: ReadonlySet<number> }
const insertedPlaceholders = Annotation.define<InlinePlaceholders>();
export const inlinePlaceholders = StateField.define<InlinePlaceholders | undefined>({
  create: () => undefined,
  update: (previous, tr) => tr.docChanged ? tr.annotation(insertedPlaceholders) : previous,
});

function unwrapEmphasis(state: EditorState, tree: Tree, style: string, start: number, end: number) {
  let inner = tree.resolveInner(start, 1);
  // An included opening mark can hide a second style immediately inside it.
  while (inner.name === "EmphasisMark" || inner.name === "StrikethroughMark") inner = tree.resolveInner(inner.to, 1);
  const touches = (pos: number, mark: SyntaxNode, symbol: string) => {
    const gap = pos < mark.from ? state.sliceDoc(pos, mark.from)
      : pos > mark.to ? state.sliceDoc(mark.to, pos) : "";
    return gap === symbol.repeat(gap.length);
  };
  for (let node: SyntaxNode | null = inner; node; node = node.parent) {
    if (node.name !== style) continue;
    const open = node.firstChild!, close = node.lastChild!;
    const symbol = state.sliceDoc(open.from, open.from + 1);
    if (!touches(start, open, symbol) || !touches(end, close, symbol)) continue;
    const changes = [{ from: open.from, to: open.to }, { from: close.from, to: close.to }];
    const mapped = state.changes(changes);
    return { changes, from: mapped.mapPos(start), to: mapped.mapPos(end) };
  }
  return null;
}

/** Inline commands preserve selected bytes, including mixed line endings. */
export function inlineTransaction(state: EditorState, kind: FormatKind): TransactionSpec | null {
  if (state.readOnly) return null;
  let insertedPlaceholder = false;
  const edit = state.changeByRange(range => {
    const from = range.from;
    let to = range.to;
    while (to > from && state.sliceDoc(to - 1, to) === "\n") to--;
    if (!range.empty && to === from) return { changes: [], range };
    if (kind === "link") {
      // A bracket with no partner would end the label early.
      const escapes = labelEscapes(state.sliceDoc(from, to)), inside = escapes.filter(at => at < to - from);
      const url = to + 1 + escapes.length + 2;
      return { changes: [{ from, insert: "[" }, ...inside.map(at => ({ from: from + at, insert: "\\" })), { from: to, insert: (inside.length < escapes.length ? "\\" : "") + "](url)" }], range: EditorSelection.range(url, url + 3) };
    }
    if (kind === "code") {
      // A code span is closed by a run of the same length, so the fence must be longer than any run inside.
      const text = state.sliceDoc(from, to);
      const run = (source: string, char: string, end: boolean) => { let n = 0; while (n < source.length && source[end ? source.length - 1 - n : n] === char) n++; return n; };
      const pad = text.startsWith("`") || text.endsWith("`") || text.length > 1 && text.startsWith(" ") && text.endsWith(" ") && text.trim() ? " " : "";
      const left = state.sliceDoc(state.doc.lineAt(from).from, from);
      const right = state.sliceDoc(to, state.doc.lineAt(to).to);
      const padding = pad && left.endsWith(pad) && right.startsWith(pad) ? 1 : 0;
      const opening = run(left.slice(0, left.length - padding), "`", true);
      const closing = run(right.slice(padding), "`", false);
      const longest = (source: string) => Math.max(0, ...[...source.matchAll(/`+/g)].map(match => match[0].length));
      const runs = (source: string, length: number) => [...source.matchAll(/`+/g)].some(match => match[0].length === length);
      if (opening && opening === closing && !runs(text, opening)) {
        const outside = opening + padding;
        return { changes: [{ from: from - outside, to: from }, { from: to, to: to + outside }], range: EditorSelection.range(from - outside, to - outside) };
      }
      const wrapped = Math.min(run(text, "`", false), run(text, "`", true));
      if (wrapped && text.length >= wrapped * 2 && !runs(text.slice(wrapped, text.length - wrapped), wrapped)) {
        return { changes: [{ from, to: from + wrapped }, { from: to - wrapped, to }], range: EditorSelection.range(from, to - wrapped * 2) };
      }
      const fence = "`".repeat(longest(text) + 1);
      return { changes: [{ from, insert: fence + pad }, { from: to, insert: pad + fence }], range: EditorSelection.range(from + fence.length + pad.length, to + fence.length + pad.length) };
    }
    const mark = marks[kind];
    if (range.empty) {
      const start = from - mark.length;
      // An empty pair has no syntax node. Remove it only if this command inserted it.
      const placeholders = state.field(inlinePlaceholders, false);
      if (placeholders?.mark === mark && placeholders.positions.has(from)) {
        return { changes: [{ from: start, to: from + mark.length }], range: EditorSelection.cursor(start) };
      }
      insertedPlaceholder = true;
      return { changes: [{ from, insert: mark + mark }], range: EditorSelection.cursor(from + mark.length) };
    }
    const wrap = (start: number, end: number) => {
      // CommonMark's punctuation flanking rule forbids an opening/closing mark
      // between a word character outside the selection and punctuation inside it.
      const word = /[^\s\p{P}\p{S}]/u;
      if (punctuation.test(state.sliceDoc(start, start + 1)) && word.test(state.sliceDoc(Math.max(0, start - 1), start))) {
        const line = state.doc.lineAt(start);
        start -= /[^\s\p{P}\p{S}]+$/u.exec(state.sliceDoc(line.from, start))?.[0].length ?? 0;
      }
      if (punctuation.test(state.sliceDoc(end - 1, end)) && word.test(state.sliceDoc(end, end + 1))) {
        const line = state.doc.lineAt(end);
        end += /^[^\s\p{P}\p{S}]+/u.exec(state.sliceDoc(end, line.to))?.[0].length ?? 0;
      }
      return { changes: [{ from: start, insert: mark }, { from: end, insert: mark }], from: start + mark.length, to: end + mark.length };
    };
    const tree = ensureSyntaxTree(state, state.doc.lineAt(to).to) ?? syntaxTree(state);
    const lineContent = (start: number, finish: number) => {
      const selected = state.sliceDoc(start, finish);
      finish = start + selected.trimEnd().length;
      start += selected.length - selected.trimStart().length;
      while (start < finish) {
        const prefix = tree.resolveInner(start, 1);
        if (!/^(?:Header|Quote|List|Task)Mark(?:er)?$/.test(prefix.name) || prefix.from !== start || prefix.to > finish) break;
        start = prefix.to;
        start += state.sliceDoc(start, finish).match(/^[ \t]*/)?.[0].length ?? 0;
      }
      const closing = tree.resolveInner(finish, -1);
      if (start < finish && closing.name === "HeaderMark" && closing.to === finish && closing.from >= start) {
        finish = start + state.sliceDoc(start, closing.from).trimEnd().length;
      }
      return { start, finish };
    };
    const selectedRange = (start: number, end: number) =>
      EditorSelection.range(range.anchor > range.head ? end : start, range.anchor > range.head ? start : end);
    const firstLine = state.doc.lineAt(from), lastLine = state.doc.lineAt(to);
    if (firstLine.number !== lastLine.number) {
      const { start } = lineContent(from, firstLine.to);
      const { finish } = lineContent(lastLine.from, to);
      const whole = unwrapEmphasis(state, tree, styles[kind], start, finish);
      if (whole) return { changes: whole.changes, range: selectedRange(whole.from, whole.to) };
    }
    const changes: ChangeSpec[] = [];
    let delta = 0, first: number | undefined, last = 0;
    for (let at = from; at < to;) {
      const end = Math.min(to, state.doc.lineAt(at).to);
      const { start, finish } = lineContent(at, end);
      at = end + 1;
      if (start >= finish) continue;
      const edit = unwrapEmphasis(state, tree, styles[kind], start, finish) ?? wrap(start, finish);
      changes.push(...edit.changes);
      first ??= edit.from + delta;
      last = edit.to + delta;
      for (const change of edit.changes) delta += "insert" in change ? change.insert!.length : change.from - change.to!;
    }
    return first === undefined ? { changes, range } : { changes, range: selectedRange(first, last) };
  });
  if (edit.changes.empty) return null;
  let changes = edit.changes, selection = edit.selection;
  const next = changes.apply(state.doc);
  const final = state.doc.lines > 1 && state.doc.line(state.doc.lines).length === 0;
  const nextFinal = next.lines > 1 && next.line(next.lines).length === 0;
  if (final !== nextFinal) {
    let line = next.lines;
    while (line > 1 && next.line(line).length === 0) line--;
    const ending = final ? ChangeSet.of({ from: next.length, insert: "\n" }, next.length)
      : ChangeSet.of({ from: next.line(line).to, to: next.length }, next.length);
    changes = changes.compose(ending); selection = selection.map(ending);
  }
  const annotations: Annotation<unknown>[] = [isolateHistory.of("full")];
  if (insertedPlaceholder && kind !== "code" && kind !== "link") {
    const mark = marks[kind];
    const positions = new Set<number>();
    edit.changes.iterChanges((from, to, start, _end, text) => {
      if (from === to && text.toString() === mark + mark) positions.add(start + mark.length);
    }, true);
    annotations.push(insertedPlaceholders.of({ mark, positions }));
  }
  return { changes, selection, annotations, userEvent: "input.format" };
}
