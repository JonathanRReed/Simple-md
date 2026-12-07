import { ChangeSet, EditorSelection, type EditorState, type TransactionSpec } from "@codemirror/state";
import { isolateHistory } from "@codemirror/commands";
import { labelEscapes } from "./paste-context.js";

export type FormatKind = "bold" | "italic" | "code" | "strike" | "link";
const marks: Record<Exclude<FormatKind, "link">, string> = { bold: "**", italic: "*", code: "`", strike: "~~" };

/** Inline commands preserve selected bytes, including mixed line endings. */
export function inlineTransaction(state: EditorState, kind: FormatKind): TransactionSpec | null {
  if (state.readOnly) return null;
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
    const text = state.sliceDoc(from, to);
    const run = (source: string, char: string, end: boolean) => { let n = 0; while (n < source.length && source[end ? source.length - 1 - n : n] === char) n++; return n; };
    if (kind === "code") {
      // A code span is closed by a run of the same length, so the fence must be longer than any run inside.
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
    const mark = marks[kind], len = mark.length;
    if (kind === "bold" || kind === "italic") {
      // One asterisk is italic, two are bold and three are both. Count the run, so Italic on **bold** adds to it.
      const has = (stars: number) => kind === "italic" ? stars % 2 === 1 : stars >= 2;
      const outside = Math.min(3, run(state.sliceDoc(Math.max(0, from - 3), from), "*", true), run(state.sliceDoc(to, to + 3), "*", false));
      if (has(outside)) return { changes: [{ from: from - len, to: from }, { from: to, to: to + len }], range: EditorSelection.range(from - len, to - len) };
      const wrapped = Math.min(3, run(text, "*", false), run(text, "*", true));
      if (text.length >= wrapped * 2 && has(wrapped)) return { changes: [{ from, to: from + len }, { from: to - len, to }], range: EditorSelection.range(from, to - len * 2) };
      return { changes: [{ from, insert: mark }, { from: to, insert: mark }], range: EditorSelection.range(from + len, to + len) };
    }
    if (state.sliceDoc(from - len, from) === mark && state.sliceDoc(to, to + len) === mark) {
      return { changes: [{ from: from - len, to: from }, { from: to, to: to + len }], range: EditorSelection.range(from - len, to - len) };
    }
    if (text.length >= len * 2 && text.startsWith(mark) && text.endsWith(mark)) {
      return { changes: [{ from, to: from + len }, { from: to - len, to }], range: EditorSelection.range(from, to - len * 2) };
    }
    return { changes: [{ from, insert: mark }, { from: to, insert: mark }], range: EditorSelection.range(from + len, to + len) };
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
  return { changes, selection, annotations: isolateHistory.of("full"), userEvent: "input.format" };
}
