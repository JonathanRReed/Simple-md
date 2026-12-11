import type { SyntaxNode } from "@lezer/common";
import { parser, GFM } from "@lezer/markdown";
import { changedSelection, dominantEnding, preserveFinalNewline, sourceLines, type SourceEdit, type SourceOffset, type SourceSelection, type SourceLine } from "./source-edit.js";

export interface CellRange { from: number; to: number }
/** Only escaped pipes are cell contents, including inside code spans. */
export function rowCells(line: string): CellRange[] {
  const pipes: number[] = [];
  for (let i = 0; i < line.length; i++) {
    if (line[i] === "\\") { i++; continue; }
    if (line[i] === "|") pipes.push(i);
  }
  const cells: CellRange[] = [];
  let from = 0;
  for (const pipe of pipes) { cells.push({ from, to: pipe }); from = pipe + 1; }
  cells.push({ from, to: line.length });
  if (pipes.length && !line.slice(0, pipes[0]).trim()) cells.shift();
  if (pipes.length && !line.slice(pipes.at(-1)! + 1).trim()) cells.pop();
  return cells;
}
export function separator(line: string): boolean {
  const cells = rowCells(line);
  return cells.length > 0 && cells.every(cell => /^:?-+:?$/.test(line.slice(cell.from, cell.to).trim()));
}
const markdownTables = parser.configure(GFM);
type TableLine = SourceLine & { wholeFrom: number; prefix: string };
function lineIndex(lines: readonly SourceLine[], position: number): number {
  let lo = 0, hi = lines.length;
  while (lo < hi) { const mid = (lo + hi) >>> 1; if (lines[mid]!.end <= position) lo = mid + 1; else hi = mid; }
  return Math.min(lo, lines.length - 1);
}
function tableContext(text: string, lines: TableLine[], index: number): { start: number; end: number } | null {
  const active = lines[index];
  if (!active) return null;
  let found: { start: number; end: number } | null = null;
  const source = text.replace(/^\uFEFF/, " ").replace(/\r\n|\r/g, "\n");
  const parsedLines = sourceLines(source);
  const rawOffset = (position: number) => {
    const at = lineIndex(parsedLines, position);
    return (at === 0 ? 0 : lines[at]!.wholeFrom) + position - parsedLines[at]!.from;
  };
  markdownTables.parse(source).iterate({ from: parsedLines[index]!.from, to: parsedLines[index]!.to, enter(ref) {
    if (ref.name !== "Table") return;
    const first = ref.node.firstChild, last = ref.node.lastChild;
    if (!first || !last) return false;
    found = { start: lineIndex(lines, rawOffset(first.from)), end: lineIndex(lines, rawOffset(last.to)) };
    for (let row: SyntaxNode | null = first; row; row = row.nextSibling) {
      const rowFrom = rawOffset(row.from), at = lineIndex(lines, rowFrom), line = lines[at]!;
      const from = Math.min(line.to, rowFrom);
      lines[at] = { ...line, prefix: text.slice(line.wholeFrom, from), from, text: text.slice(from, line.to) };
    }
    return false;
  } });
  return found;
}
export function tableAt(lines: readonly string[], index: number): { start: number; end: number } | null {
  const text = lines.join("\n");
  return tableContext(text, sourceLines(text).map(line => ({ ...line, wholeFrom: line.from, prefix: "" })), index);
}
export function tableRowContentStart(line: string): number {
  return /^(?:[ \t]*>[ \t]?)*[ \t]*/.exec(line)![0].length;
}
export function continuationPrefix(prefix: string): string {
  return prefix.replace(/(?:[-+*]|\d+[.)])[ \t]+$/, marker => " ".repeat(marker.length));
}
export function columnAt(line: string, offset: number): number {
  const cells = rowCells(line);
  const col = cells.findIndex(cell => offset <= cell.to);
  return col < 0 ? Math.max(0, cells.length - 1) : col;
}
export function contentOffset(line: string, column: number): number {
  const cell = rowCells(line)[column];
  if (!cell) return line.length;
  const raw = line.slice(cell.from, cell.to);
  if (!raw.trim()) return cell.from + (raw.length >= 2 ? 1 : raw.length);
  return cell.from + (/^[ \t]*/.exec(raw)?.[0].length ?? 0);
}
export type TableCommand = "insert-table" | "row-above" | "row-below" | "column-left" | "column-right" | "delete-row" | "delete-column" | "row-up" | "row-down" | "align-left" | "align-center" | "align-right" | "align-none" | "format";
function formatRowCells(line: string): CellRange[] {
  const pipes: number[] = [];
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === "\\") { i++; continue; }
    if (ch === "`") {
      let ticks = 1;
      while (line[i + ticks] === "`") ticks++;
      let close = -1;
      for (let j = i + ticks; j < line.length; j++) {
        if (line[j] !== "`") continue;
        let run = 1;
        while (line[j + run] === "`") run++;
        if (run === ticks) { close = j + run - 1; break; }
        j += run - 1;
      }
      if (close >= 0) { i = close; continue; }
      i += ticks - 1;
      continue;
    }
    if (ch === "|") pipes.push(i);
  }
  const cells: CellRange[] = [];
  let from = 0;
  for (const pipe of pipes) { cells.push({ from, to: pipe }); from = pipe + 1; }
  cells.push({ from, to: line.length });
  if (pipes.length && !line.slice(0, pipes[0]).trim()) cells.shift();
  if (pipes.length && !line.slice(pipes.at(-1)! + 1).trim()) cells.pop();
  return cells;
}
function tableEditRaw(text: string, selection: SourceSelection, command: TableCommand): SourceEdit | null {
  const eol = dominantEnding(text), lines = sourceLines(text).map(line => ({ ...line, wholeFrom: line.from, prefix: "" }));
  const bom = text.startsWith("\uFEFF") ? 1 : 0;
  selection = { from: Math.max(bom, selection.from), to: Math.max(bom, selection.to) };
  const index = lines.findIndex(line => selection.from <= line.to);
  if (command === "insert-table") {
    // Insert after the selection and keep it. A table needs a blank line on each side, or neighbouring text joins it.
    const at = selection.to, end = lines.findIndex(line => at <= line.to), line = lines[end]!;
    const before = at > line.from ? eol + eol : lines[end - 1]?.text.trim() ? eol : "";
    const after = at < line.to ? eol + eol : lines[end + 1]?.text.trim() ? eol : "";
    const insert = `${before}| Header | Header |${eol}| --- | --- |${eol}|  |  |${eol}|  |  |${after}`;
    const cursor = at + before.length + 2;
    return { changes: [{ from: at, to: at, insert }], selection: { from: cursor, to: cursor + 6 } };
  }
  const table = tableContext(text, lines, index);
  if (!table) return null;
  const row = lines[index]!, col = columnAt(row.text, selection.from - row.from);
  const count = rowCells(lines[table.start]!.text).length;
  const prefix = continuationPrefix(row.prefix);
  const newRow = () => `|${Array<string>(count).fill("  ").join("|")}|`;
  if (command === "row-above" || command === "row-below") {
    if (index === table.start && command === "row-above") {
      const blank = newRow(), delimiter = lines[table.start + 1]!;
      const cursor = row.from + contentOffset(blank, col);
      return { changes: [{ from: row.from, to: row.to, insert: blank }, { from: delimiter.to, to: delimiter.to, insert: eol + prefix + row.text }], selection: { from: cursor, to: cursor } };
    }
    // Inserting on the delimiter creates the first body row.
    const target = Math.max(table.start + 2, index + (command === "row-below" ? 1 : 0));
    const before = target > table.end;
    const at = before ? lines[table.end]!.to : lines[target]!.wholeFrom;
    const insert = before ? eol + prefix + newRow() : prefix + newRow() + eol;
    const cursor = at + (before ? eol.length : 0) + prefix.length + contentOffset(newRow(), col);
    return { changes: [{ from: at, to: at, insert }], selection: { from: cursor, to: cursor } };
  }
  if (command === "delete-row") {
    if (index === table.start + 1) return null;
    if (index === table.start) {
      const firstBody = lines[table.start + 2];
      if (table.end === table.start + 1 || !firstBody) {
        const from = row.wholeFrom, to = lines[table.end]!.to;
        return { changes: [{ from, to, insert: "" }], selection: { from, to: from } };
      }
      const changes = [{ from: row.from, to: row.to, insert: firstBody.text }, firstBody.ending
        ? { from: firstBody.wholeFrom, to: firstBody.end, insert: "" }
        : { from: lines[table.start + 1]!.to, to: firstBody.to, insert: "" }];
      const cursor = row.from + contentOffset(firstBody.text, col);
      return { changes, selection: { from: cursor, to: cursor } };
    }
    const change = row.ending ? { from: row.wholeFrom, to: row.end, insert: "" } : { from: lines[index - 1]!.to, to: row.to, insert: "" };
    if (index < table.end) {
      const nextRow = lines[index + 1]!;
      const nextCol = Math.min(col, Math.max(0, rowCells(nextRow.text).length - 1));
      const cursor = row.wholeFrom + nextRow.prefix.length + contentOffset(nextRow.text, nextCol);
      return { changes: [change], selection: { from: cursor, to: cursor } };
    }
    const prevIndex = index - 1 > table.start + 1 ? index - 1 : table.start;
    const prevRow = lines[prevIndex]!;
    const prevCol = Math.min(col, Math.max(0, rowCells(prevRow.text).length - 1));
    const cursor = prevRow.from + contentOffset(prevRow.text, prevCol);
    return { changes: [change], selection: { from: cursor, to: cursor } };
  }
  if (command === "row-up" || command === "row-down") {
    if (index === table.start + 1) return null;
    let other = index + (command === "row-up" ? -1 : 1);
    if (other === table.start + 1) other += command === "row-up" ? -1 : 1;
    if (other < table.start || other > table.end) return null;
    const target = lines[other]!;
    const changes = [{ from: row.from, to: row.to, insert: target.text }, { from: target.from, to: target.to, insert: row.text }].sort((a, b) => a.from - b.from);
    const cursor = target.from + (other > index ? target.text.length - row.text.length : 0) + Math.min(selection.from - row.from, row.text.length);
    return { changes, selection: { from: cursor, to: cursor } };
  }
  if (command === "format") {
    const tableLines = lines.slice(table.start, table.end + 1);
    const parsed = tableLines.map(line => formatRowCells(line.text));
    const cols = Math.max(1, ...parsed.map(cells => cells.length));
    const delimCells = parsed[1] ?? [];
    const alignments = Array.from({ length: cols }, (_, c) => {
      const cell = delimCells[c];
      const mark = cell ? tableLines[1]!.text.slice(cell.from, cell.to).trim() : "---";
      return { left: mark.startsWith(":"), right: mark.endsWith(":") };
    });
    const contents = tableLines.map((line, r) =>
      Array.from({ length: cols }, (_, c) => {
        const cell = parsed[r]![c];
        return cell ? line.text.slice(cell.from, cell.to).trim() : "";
      }),
    );
    const cellWidth = (value: string) => [...value].length;
    const widths = Array.from({ length: cols }, (_, c) => {
      const align = alignments[c]!;
      let width = 3 + (align.left ? 1 : 0) + (align.right ? 1 : 0);
      for (let r = 0; r < tableLines.length; r++) {
        if (r === 1) continue;
        width = Math.max(width, cellWidth(contents[r]![c]!));
      }
      return width;
    });
    const formatted = tableLines.map((_line, r) => {
      if (r === 1) {
        const marks = widths.map((w, c) => {
          const { left, right } = alignments[c]!;
          const dashes = Math.max(1, w - (left ? 1 : 0) - (right ? 1 : 0));
          return `${left ? ":" : ""}${"-".repeat(dashes)}${right ? ":" : ""}`;
        });
        return `| ${marks.join(" | ")} |`;
      }
      const padded = widths.map((w, c) => {
        const value = contents[r]![c]!;
        return value + " ".repeat(Math.max(0, w - cellWidth(value)));
      });
      return `| ${padded.join(" | ")} |`;
    });
    const changes = tableLines.flatMap((line, r) =>
      formatted[r] === line.text ? [] : [{ from: line.from, to: line.to, insert: formatted[r]! }],
    );
    if (!changes.length) return { changes: [], selection };
    const activeRow = index - table.start;
    const activeCells = parsed[activeRow]!;
    const localPos = selection.from - row.from;
    let targetCol = activeCells.findIndex(cell => localPos <= cell.to);
    if (targetCol < 0) targetCol = Math.max(0, activeCells.length - 1);
    targetCol = Math.min(targetCol, cols - 1);
    const activeCell = activeCells[targetCol];
    let offsetInTrimmed = 0;
    if (activeCell) {
      const raw = row.text.slice(activeCell.from, activeCell.to);
      const leadingWs = /^[ \t]*/.exec(raw)?.[0].length ?? 0;
      const trimmed = raw.trim();
      offsetInTrimmed = Math.max(0, Math.min(trimmed.length, localPos - activeCell.from - leadingWs));
    }
    let deltaBefore = 0;
    for (let r = 0; r < activeRow; r++) deltaBefore += formatted[r]!.length - tableLines[r]!.text.length;
    const formattedRow = formatted[activeRow]!;
    const targetCell = formatRowCells(formattedRow)[targetCol];
    const cellStart = targetCell ? targetCell.from + 1 : 2;
    const maxInCell = activeRow === 1 ? widths[targetCol]! : contents[activeRow]![targetCol]!.length;
    const cursor = row.from + deltaBefore + cellStart + Math.min(offsetInTrimmed, maxInCell);
    return { changes, selection: { from: cursor, to: cursor } };
  }
  if (command.startsWith("align-")) {
    const delimiter = lines[table.start + 1]!, cell = rowCells(delimiter.text)[col];
    if (!cell) return null;
    const raw = delimiter.text.slice(cell.from, cell.to), mark = raw.trim();
    const from = delimiter.from + cell.from + raw.indexOf(mark);
    const dashes = mark.replace(/:/g, "");
    const insert = (command === "align-left" || command === "align-center" ? ":" : "") + dashes + (command === "align-right" || command === "align-center" ? ":" : "");
    return changedSelection(selection, [{ from, to: from + mark.length, insert }]);
  }
  if (command === "delete-column" && count === 1) {
    const from = lines[table.start]!.wholeFrom, to = lines[table.end]!.to;
    return { changes: [{ from, to, insert: "" }], selection: { from, to: from } };
  }
  const changes = lines.slice(table.start, table.end + 1).flatMap((line, offset) => {
    const cells = rowCells(line.text), cell = cells[col];
    if (!cell) return [];
    if (command === "delete-column") {
      if (count === 2 && !line.text.trimStart().startsWith("|") && !line.text.trimEnd().endsWith("|")) {
        const remaining = cells.filter((_cell, index) => index !== col).map(cell => line.text.slice(cell.from, cell.to)).join("|");
        return [{ from: line.from, to: line.to, insert: "|" + remaining + "|" }];
      }
      const from = col === cells.length - 1 ? cell.from - 1 : cell.from;
      const to = col === cells.length - 1 ? cell.to : cell.to + 1;
      return [{ from: line.from + Math.max(0, from), to: line.from + to, insert: "" }];
    }
    const right = command === "column-right";
    const at = line.from + (right ? cell.to : cell.from);
    const content = offset === 1 ? " --- " : "  ";
    return [{ from: at, to: at, insert: right ? "|" + content + (col === cells.length - 1 && !line.text.trimEnd().endsWith("|") ? "|" : "") : (col === 0 && !line.text.trimStart().startsWith("|") ? "|" : "") + content + "|" }];
  });
  if (command === "column-left" || command === "column-right") {
    let deltaBefore = 0;
    let rowChange: { from: number; to: number; insert: string } | undefined;
    for (const change of changes) {
      if (change.from < row.from) deltaBefore += change.insert.length - (change.to - change.from);
      else if (change.from >= row.from && change.to <= row.to) rowChange = change;
    }
    if (rowChange) {
      const localFrom = rowChange.from - row.from;
      const localTo = rowChange.to - row.from;
      const updated = row.text.slice(0, localFrom) + rowChange.insert + row.text.slice(localTo);
      const targetCol = command === "column-right" ? col + 1 : col;
      const cursor = row.from + deltaBefore + contentOffset(updated, Math.min(targetCol, Math.max(0, rowCells(updated).length - 1)));
      return { changes, selection: { from: cursor, to: cursor } };
    }
  }
  return changedSelection(selection, changes);
}

export function tableEdit(text: string, selection: SourceSelection<SourceOffset>, command: TableCommand): SourceEdit | null {
  const edit = tableEditRaw(text, selection, command);
  return edit ? preserveFinalNewline(text, edit) : null;
}

export function formatTable(text: string, selection: SourceSelection<SourceOffset>): SourceEdit | null {
  return tableEdit(text, selection, "format");
}
