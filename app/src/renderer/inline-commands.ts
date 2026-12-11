import { ensureSyntaxTree, language, syntaxTree } from "@codemirror/language";
import { ChangeSet, EditorSelection, type ChangeSpec, type EditorState, type TransactionSpec } from "@codemirror/state";
import { isolateHistory } from "@codemirror/commands";
import type { Tree, SyntaxNode } from "@lezer/common";
import type { DelimiterType, MarkdownConfig } from "@lezer/markdown";
import { displayMathAt } from "../shared/github-math.js";
import { displayMath, mathLines, mergeRegions, type Region } from "./live-regions.js";
import { getMdxRanges } from "./mdx-syntax.js";
import { metadataEnd } from "./metadata.js";
import { labelEscapes } from "./paste-context.js";

export type FormatKind = "bold" | "italic" | "code" | "strike" | "link";
const marks: Record<Exclude<FormatKind, "link">, string> = { bold: "**", italic: "*", code: "`", strike: "~~" };
const styles = { bold: "StrongEmphasis", italic: "Emphasis", strike: "Strikethrough" };
const punctuation = /[\p{P}\p{S}]/u;
interface SpanEdit { changes: { from: number; to?: number; insert?: string }[]; from: number; to: number }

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

function unwrapEmphasis(state: EditorState, tree: Tree, style: string, start: number, end: number): SpanEdit | null {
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

function proseBlocks(tree: Tree, from: number, to: number): Region[] {
  const blocks: Region[] = [];
  tree.iterate({ from, to, enter(node) {
    if (node.to <= from || node.from >= to) return false;
    if (/^(?:Paragraph|Task|(?:ATX|Setext)Heading\d)$/.test(node.name)) {
      blocks.push({ from: node.from, to: node.to });
      return false;
    }
    return /^(?:Document|Blockquote|ListItem|BulletList|OrderedList)$/.test(node.name);
  } });
  return blocks;
}

/** Inline commands preserve selected bytes, including mixed line endings. */
export function inlineTransaction(state: EditorState, kind: FormatKind, mdx = getMdxRanges(state)): TransactionSpec | null {
  if (state.readOnly) return null;
  let protectedRegions: Region[] | undefined;
  let tree: Tree | undefined;
  const edit = state.changeByRange(range => {
    const from = range.from;
    let to = range.to;
    while (to > from && state.sliceDoc(to - 1, to) === "\n") to--;
    if (!range.empty && to === from) return { changes: [], range };
    if (kind === "link") {
      if (range.empty) {
        return { changes: [{ from, insert: "[](url)" }], range: EditorSelection.cursor(from + 1) };
      }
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
      if (start >= 0 && state.sliceDoc(start, from + mark.length) === mark + mark) {
        return { changes: [{ from: start, to: from + mark.length }], range: EditorSelection.cursor(start) };
      }
      return { changes: [{ from, insert: mark + mark }], range: EditorSelection.cursor(from + mark.length) };
    }
    const wrap = (start: number, end: number): SpanEdit => {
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
    const parser = state.facet(language)?.parser;
    const parsed = tree ??= ensureSyntaxTree(state, state.doc.lineAt(state.selection.ranges.findLast(selected => !selected.empty)!.to).to)
      ?? parser?.parse(state.doc.toString()) ?? syntaxTree(state);
    const metadata = metadataEnd(state);
    if (to <= metadata) return { changes: [], range };
    protectedRegions ??= mergeRegions([
      ...displayMath(state, parsed, mathLines(state), metadata, mdx.filter(range => range.kind !== "jsx-flow" && range.kind !== "jsx-text")),
      // Inline JSX and expressions are part of their sentence, so markers may go around them.
      ...mdx.flatMap(({ kind, start, end, syntax }) =>
        kind === "jsx-text" || kind === "expression-text" ? []
          : kind === "jsx-flow"
            ? [{ from: start, to: start + 1 }, { from: end - 1, to: end }, ...syntax.map(span => ({ from: span.start, to: span.end }))]
            : [{ from: start, to: end }]),
    ]);
    const insideExpression = (at: number) => mdx.some(({ kind, start, end }) => kind === "expression-text" && start < at && at < end);
    const lineContent = (start: number, finish: number) => {
      const selected = state.sliceDoc(start, finish);
      finish = start + selected.trimEnd().length;
      start += selected.length - selected.trimStart().length;
      while (start < finish) {
        const prefix = parsed.resolveInner(start, 1);
        if (!/^(?:Header|Quote|List|Task)Mark(?:er)?$/.test(prefix.name) || prefix.from !== start || prefix.to > finish) break;
        start = prefix.to;
        start += state.sliceDoc(start, finish).match(/^[ \t]*/)?.[0].length ?? 0;
      }
      const closing = parsed.resolveInner(finish, -1);
      if (start < finish && closing.name === "HeaderMark" && closing.to === finish && closing.from >= start) {
        finish = start + state.sliceDoc(start, closing.from).trimEnd().length;
      }
      return { start, finish };
    };
    const selectedRange = (start: number, end: number) =>
      EditorSelection.range(range.anchor > range.head ? end : start, range.anchor > range.head ? start : end);
    const spans: { start: number; finish: number; unwrap: SpanEdit | null }[] = [];
    let blocked = 0;
    const startOfSelection = Math.max(from, metadata);
    for (const block of parser ? proseBlocks(parsed, startOfSelection, to) : [{ from: startOfSelection, to }]) {
      const opening = state.doc.lineAt(block.from);
      if (block.from > opening.from && state.sliceDoc(block.from, block.from + 2) === "$$") {
        // A display math block inside a quote or list starts after its Markdown prefix.
        const endLine = state.doc.lineAt(block.to).number;
        if (displayMathAt(opening.number, endLine + 1, number => {
          const line = state.doc.line(number);
          const content = lineContent(line.from, line.to);
          return state.sliceDoc(content.start, content.finish);
        })) continue;
      }
      const lines: { start: number; finish: number }[] = [];
      const collect = () => {
        if (!lines.length) return;
        const { start } = lines[0]!, { finish } = lines.at(-1)!;
        const whole = lines.length > 1 ? unwrapEmphasis(state, parsed, styles[kind], start, finish) : null;
        if (whole) spans.push({ start, finish, unwrap: whole });
        else for (const line of lines) spans.push({
          ...line, unwrap: unwrapEmphasis(state, parsed, styles[kind], line.start, line.finish),
        });
        lines.length = 0;
      };
      const end = Math.min(to, block.to);
      for (let at = Math.max(startOfSelection, block.from); at < end;) {
        const line = state.doc.lineAt(at);
        const content = lineContent(at, Math.min(end, line.to));
        while (protectedRegions[blocked] && protectedRegions[blocked]!.to <= content.start) blocked++;
        if ((protectedRegions[blocked] && protectedRegions[blocked]!.from < content.finish) ||
          insideExpression(content.start) || insideExpression(content.finish)) collect();
        else if (content.start < content.finish) lines.push(content);
        at = line.to + 1;
      }
      collect();
    }
    const remove = spans.every(span => span.unwrap);
    const changes: ChangeSpec[] = [];
    let delta = 0, first: number | undefined, last = 0;
    for (const { start, finish, unwrap } of spans) {
      const edit = remove ? unwrap! : unwrap ? { changes: [], from: start, to: finish } : wrap(start, finish);
      changes.push(...edit.changes);
      first ??= edit.from + delta;
      last = edit.to + delta;
      for (const change of edit.changes) delta += (change.insert?.length ?? 0) + change.from - (change.to ?? change.from);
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
  return { changes, selection, annotations: isolateHistory.of("full"), userEvent: "input.format" };
}
