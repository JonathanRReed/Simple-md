import { createMarkdownParser } from "../shared/markdown-parser.js";
import { frontmatterClose } from "../shared/frontmatter-fence.js";
import { taskMarkerPositions } from "./tasks.js";
import type { MdxResult } from "../shared/render-core.js";
import { changedSelection, dominantEnding, preserveFinalNewline, sourceLines, type SourceEdit, type SourceOffset, type SourceSelection } from "./source-edit.js";

const markdown = createMarkdownParser();

export type BlockCommand = "body" | `heading-${1 | 2 | 3 | 4 | 5 | 6}` | "bullet-list" | "number-list" | "task-list" | "quote" | "code-block" | "rule" | "footnote" | "toggle-task";

// Keep indentation and enclosing quotes when changing the innermost block prefix.
function prefix(line: string) {
  const quote = /^(?:[ \t]*>[ \t]?)*[ \t]*/.exec(line)![0];
  const rest = line.slice(quote.length);
  const mark = /^(?:#{1,6}(?:[ \t]+|$)|(?:[-+*]|\d+[.)])[ \t]+(?:\[[ xX]\][ \t]+)?)/.exec(rest)?.[0] ?? "";
  return { quote, mark, rest };
}
function columnAfter(text: string, start = 0): number {
  let column = start;
  for (const char of text) column += char === "\t" ? 4 - column % 4 : 1;
  return column;
}

function listMarkerWidth(mark: string, column: number): number {
  const marker = /^(?:[-+*]|\d+[.)])[ \t]+/.exec(mark)?.[0] ?? "";
  return columnAfter(marker, column) - column;
}
function blockEditRaw(text: string, selection: SourceSelection, command: BlockCommand, mdx?: MdxResult): SourceEdit {
  const lines = sourceLines(text);
  const first = lines.findIndex(line => selection.from <= line.to);
  const last = lines.findIndex((line, index) => Math.max(selection.from, selection.to - 1) < line.end || index === lines.length - 1);
  const selected = lines.slice(first, last + 1);
  const eol = dominantEnding(text);
  const unchanged = { changes: [], selection };
  const protectedLines = new Set<number>(), continuations = new Set<number>();
  const fences = new Set<string>(), fencedLines = new Set<number>();
  const frontmatter = frontmatterClose(lines.map(line => line.text));
  if (typeof frontmatter === "number") for (let i = 0; i <= frontmatter; i++) protectedLines.add(i);
  const ranges = mdx?.ranges;
  if (ranges) for (let i = 0; i < lines.length; i++) {
    const line = lines[i]!;
    if (ranges.some(range => range.kind === "esm" && range.start <= line.to && range.end > line.from) || mdx?.error && mdx.error.start <= line.to && mdx.error.end > line.from) protectedLines.add(i);
  }
  const listNumbers = new Map<number, { next: number }>();
  const itemEnds = new Map<number, number>();
  const lists: { next: number }[] = [];
  const body = typeof frontmatter !== "number" ? text.replace(/^\uFEFF/, "") : "\n".repeat(frontmatter + 1) + text.slice(lines[frontmatter]!.end);
  for (const token of markdown.parse(body, {})) {
    if (/^(?:bullet|ordered)_list_open$/.test(token.type)) lists.push({ next: 1 });
    if (/^(?:bullet|ordered)_list_close$/.test(token.type)) lists.pop();
    if (!token.map) continue;
    const [start, end] = token.map;
    if (token.type === "fence") {
      fences.add(`${start}:${end - 1}`);
      for (let i = start; i < end; i++) fencedLines.add(i);
    }
    if (token.type === "list_item_open") {
      if (!itemEnds.has(start)) {
        listNumbers.set(start, lists.at(-1)!);
        itemEnds.set(start, end);
      }
      for (let i = start + 1; i < end; i++) {
        if (!/^(?:[-+*]|\d+[.)])[ \t]+/.test(prefix(lines[i]!.text).rest)) continuations.add(i);
      }
    }
  }
  if (command === "footnote" || command === "rule") {
    const insertion = command === "footnote" ? lines.findIndex(line => selection.to <= line.to) : first;
    if (protectedLines.has(first) || fencedLines.has(first) || protectedLines.has(insertion) || fencedLines.has(insertion)) return unchanged;
  }
  if (command === "footnote") {
    const used = new Set([...text.matchAll(/\[\^(\d+)\]/g)].map(match => Number(match[1])));
    let n = 1; while (used.has(n)) n++;
    const reference = `[^${n}]`, referenceAt = selection.to;
    const final = /[\r\n]$/.test(text);
    const definition = `${referenceAt === text.length ? eol + eol : text.length > (text.startsWith("\uFEFF") ? 1 : 0) ? final ? eol : eol + eol : ""}[^${n}]: `;
    // Two insertions at EOF must be ordered explicitly.
    const changes = referenceAt === text.length
      ? [{ from: text.length, to: text.length, insert: reference + definition + (final ? eol : "") }]
      : [{ from: referenceAt, to: referenceAt, insert: reference }, { from: text.length, to: text.length, insert: definition + (final ? eol : "") }];
    const at = text.length + reference.length + definition.length;
    return { changes, selection: { from: at, to: at } };
  }
  if (command === "code-block") {
    const from = selected[0]!.from, to = selected.at(-1)!.to;
    const body = text.slice(from, to);
    const opening = /^([ \t]*(?:>[ \t]?)*)(`{3,}|~{3,})[^\r\n]*$/.exec(selected[0]!.text);
    if (selected.some((_line, i) => protectedLines.has(first + i))) return unchanged;
    if (selected.some((_line, i) => fencedLines.has(first + i)) && !fences.has(`${first}:${last}`)) return unchanged;
    if (selected.length > 1 && opening && new RegExp(`^[ \\t]*(?:>[ \\t]?)*${opening[2]![0]}{${opening[2]!.length},}[ \\t]*$`).test(selected.at(-1)!.text)) {
      const body = selected.slice(1, -1).map(line => line.text + line.ending).join("").replace(/(?:\r\n|\r|\n)$/, "");
      const changes = [{ from, to, insert: body }];
      return changedSelection(selection, changes);
    }
    if (selected.some((_line, i) => fencedLines.has(first + i))) return unchanged;
    const container = prefix(selected[0]!.text).quote;
    if (selected.some(line => prefix(line.text).quote !== container)) return unchanged;
    const fence = "`".repeat(Math.max(3, ...[...body.matchAll(/`+/g)].map(match => match[0].length + 1)));
    const at = from + container.length;
    const changes = from === to ? [{ from, to, insert: fence + eol + eol + fence }] : [{ from: at, to: at, insert: fence + eol + container }, { from: to, to, insert: eol + container + fence }];
    return { changes, selection: { from: at + fence.length, to: at + fence.length } };
  }
  if (command === "rule") {
    const line = selected[0]!;
    const previous = lines[first - 1], next = lines[first + 1];
    const before = line.text.trim() ? eol + eol : previous?.text.trim() ? eol : "";
    const after = next?.text.trim() ? eol : line.ending ? "" : /[\r\n]$/.test(text) ? eol : "";
    return changedSelection(selection, [{ from: line.to, to: line.to, insert: before + "---" + after }]);
  }
  if (command === "toggle-task") {
    const from = selected[0]!.from, to = selected.at(-1)!.to;
    const positions = taskMarkerPositions(text, ranges);
    let index = first;
    return changedSelection(selection, positions.sort((a, b) => a - b).filter(at => {
      if (at < from || at > to) return false;
      while (index < last && at > lines[index]!.to) index++;
      return !protectedLines.has(index) && !fencedLines.has(index) && (!mdx?.error || at < mdx.error.start || at >= mdx.error.end);
    }).map(at => ({ from: at, to: at + 1, insert: text[at] === " " ? "x" : " " })));
  }
  const matches = (mark: string) => command.startsWith("heading-") ? new RegExp(`^#{${Number(command.slice(-1))}}[ \t]*$`).test(mark)
    : command === "bullet-list" ? /^[-+*]\s+$/.test(mark)
    : command === "number-list" ? /^\d+[.)]\s+$/.test(mark)
    : command === "task-list" ? /^[-+*]\s+\[[ xX]\]\s+$/.test(mark) : false;
  // A setext title's underline belongs to the line above it. Heading commands remove it instead of prefixing it.
  const heading = command.startsWith("heading-") || command === "body";
  const underline = (i: number) => heading && /^ {0,3}(?:=+|-+)[ \t]*$/.test(lines[i]?.text ?? "") && !!lines[i - 1]?.text.trim()
    && !prefix(lines[i - 1]!.text).mark && !protectedLines.has(i - 1) && !fencedLines.has(i - 1) && !protectedLines.has(i) && !fencedLines.has(i);
  const indexOf = new Map(selected.map((line, i) => [line, first + i]));
  const editable = selected.filter((line, i) => !protectedLines.has(first + i) && !fencedLines.has(first + i) && !continuations.has(first + i) && prefix(line.text).rest.trim() && !underline(first + i));
  const remove = editable.every(line => matches(prefix(line.text).mark));
  const unquote = command === "quote" && editable.every(line => /^[ \t]*>/.test(line.text));
  let number = 0;
  const listCommand = /^(?:bullet|number|task)-list$/.test(command);
  const changes = editable.flatMap(line => {
    const { quote, mark } = prefix(line.text);
    if (command === "quote") {
      const match = /^([ \t]*)>[ \t]?/.exec(line.text);
      const at = line.from + (unquote ? match![1]!.length : 0);
      return [{ from: at, to: line.from + (unquote ? match![0].length : 0), insert: unquote ? "" : "> " }];
    }
    const list = listNumbers.get(indexOf.get(line)!);
    const insert = command === "body" || remove ? "" : command.startsWith("heading-") ? "#".repeat(Number(command.slice(-1))) + " "
      : command === "bullet-list" ? "- " : command === "number-list" ? `${list ? list.next++ : ++number}. ` : "- [ ] ";
    const next = indexOf.get(line)! + 1;
    return [{ from: line.from + quote.length, to: line.from + quote.length + mark.length, insert },
      ...(underline(next) ? [{ from: line.to, to: lines[next]!.to, insert: "" }] : [])];
  });
  if (listCommand && !remove) {
    const shifts = new Map<number, { depth: number; delta: number }[]>();
    const addShift = (line: number, depth: number, delta: number) => {
      const at = shifts.get(line) ?? [];
      at.push({ depth, delta });
      shifts.set(line, at);
    };
    let index = first, lastItem = first;
    for (const change of changes) {
      while (change.from > lines[index]!.to) index++;
      const end = itemEnds.get(index);
      if (end === undefined || end <= index + 1) continue;
      const line = lines[index]!;
      const prefix = text.slice(line.from, change.from);
      const column = columnAfter(prefix);
      const delta = listMarkerWidth(change.insert, column) - listMarkerWidth(text.slice(change.from, change.to), column);
      if (!delta) continue;
      const depth = prefix.match(/>/g)?.length ?? 0;
      addShift(index + 1, depth, delta);
      addShift(end, depth, -delta);
      lastItem = Math.max(lastItem, end);
    }
    const active = new Map<number, number>();
    for (let i = first + 1; i < lastItem; i++) {
      for (const { depth, delta } of shifts.get(i) ?? []) {
        const next = (active.get(depth) ?? 0) + delta;
        if (next) active.set(depth, next);
        else active.delete(depth);
      }
      const line = lines[i]!;
      if (!active.size || !line.text.trim()) continue;
      // An outer list changes indentation before any quotes nested inside it.
      let column = 0, nextColumn = 0;
      const padding = /([ \t]*)(>[ \t]?)?/gy;
      for (let depth = 0; ; depth++) {
        const part = padding.exec(line.text)!;
        const spaces = part[1]!, quote = part[2];
        const after = columnAfter(spaces, column);
        const delta = active.get(depth) ?? 0;
        const width = Math.max(0, after - column + delta);
        if (spaces && columnAfter(spaces, nextColumn) - nextColumn !== width) {
          changes.push({ from: line.from + part.index, to: line.from + part.index + spaces.length, insert: " ".repeat(width) });
        }
        if (!quote) break;
        column = columnAfter(quote, after);
        nextColumn = columnAfter(quote, nextColumn + width);
      }
    }
    changes.sort((a, b) => a.from - b.from || a.to - b.to);
  }
  return changedSelection(selection, changes);
}

export function blockEdit(text: string, selection: SourceSelection<SourceOffset>, command: BlockCommand, mdx?: MdxResult): SourceEdit {
  const bom = text.startsWith("\uFEFF") ? 1 : 0;
  const bounded = { from: Math.max(bom, selection.from), to: Math.max(bom, selection.to) };
  return preserveFinalNewline(text, blockEditRaw(text, bounded, command, mdx));
}
