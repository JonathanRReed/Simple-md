import { syntaxTree } from "@codemirror/language";
import { ChangeSet, EditorSelection, type ChangeSpec, type EditorState, type TransactionSpec } from "@codemirror/state";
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
    const wrapped = (start: number, end: number) => {
      const text = state.sliceDoc(start, end);
      const before = state.sliceDoc(Math.max(0, start - 3), start);
      const after = state.sliceDoc(end, end + 3);
      const remove = (size: number, outside: boolean) => {
        const from = outside ? start - size : start, to = outside ? end + size : end;
        return {
          changes: [{ from, to: from + size }, { from: to - size, to }],
          from, to: to - size * 2,
        };
      };
      const symbols = kind === "italic" ? ["_", "*"] : [marks[kind][0]!];
      for (const symbol of symbols) {
        const size = (count: number) => symbol === "_" ? count === 1 || count === 3 ? 1 : 0
          : kind === "strike" ? count <= 2 ? count : 0
          : kind === "italic" ? count % 2 : count >= 2 ? 2 : 0;
        const outside = Math.min(run(before, symbol, true), run(after, symbol, false));
        if (outside && size(outside)) return remove(size(outside), true);
        const inside = Math.min(run(text, symbol, false), run(text, symbol, true));
        if (inside && text.length >= inside * 2 && size(inside)) return remove(size(inside), false);
      }
      // CommonMark's punctuation flanking rule forbids an opening/closing mark
      // between a word character outside the selection and punctuation inside it.
      const word = /[^\s\p{P}\p{S}]/u, punctuation = /[\p{P}\p{S}]/u;
      if (punctuation.test(text[0] ?? "") && word.test(before.slice(-1))) {
        const line = state.doc.lineAt(start);
        start -= /[^\s\p{P}\p{S}]+$/u.exec(state.sliceDoc(line.from, start))?.[0].length ?? 0;
      }
      if (punctuation.test(text.slice(-1)) && word.test(after[0] ?? "")) {
        const line = state.doc.lineAt(end);
        end += /^[^\s\p{P}\p{S}]+/u.exec(state.sliceDoc(end, line.to))?.[0].length ?? 0;
      }
      const mark = marks[kind];
      return { changes: [{ from: start, insert: mark }, { from: end, insert: mark }], from: start + mark.length, to: end + mark.length };
    };
    if (range.empty) {
      const edit = wrapped(from, to);
      return { changes: edit.changes, range: EditorSelection.cursor(edit.from) };
    }
    const changes: ChangeSpec[] = [];
    let delta = 0, first: number | undefined, last = 0;
    const tree = syntaxTree(state);
    for (let at = from; at < to;) {
      const end = Math.min(to, state.doc.lineAt(at).to);
      const selected = state.sliceDoc(at, end);
      let start = at + selected.length - selected.trimStart().length;
      let finish = at + selected.trimEnd().length;
      at = end + 1;
      while (start < finish) {
        const mark = tree.resolveInner(start, 1);
        if (!/^(?:Header|Quote|List|Task)Mark(?:er)?$/.test(mark.name) || mark.from !== start || mark.to > finish) break;
        start = mark.to;
        start += state.sliceDoc(start, finish).match(/^[ \t]*/)?.[0].length ?? 0;
      }
      const closing = tree.resolveInner(finish, -1);
      if (start < finish && closing.name === "HeaderMark" && closing.to === finish && closing.from >= start) {
        finish = start + state.sliceDoc(start, closing.from).trimEnd().length;
      }
      if (start >= finish) continue;
      const edit = wrapped(start, finish);
      changes.push(...edit.changes);
      first ??= edit.from + delta;
      last = edit.to + delta;
      for (const change of edit.changes) delta += "insert" in change ? change.insert!.length : change.from - change.to!;
    }
    return first === undefined ? { changes, range } : { changes, range: EditorSelection.range(range.anchor > range.head ? last : first, range.anchor > range.head ? first : last) };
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
