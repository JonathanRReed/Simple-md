import { syntaxTree } from "@codemirror/language";
import { type EditorState, Prec } from "@codemirror/state";
import { type EditorView, keymap } from "@codemirror/view";
import type { SyntaxNode } from "@lezer/common";

import { rowCells, separator, tableAt, columnAt, contentOffset, continuationPrefix, tableRowContentStart } from "./table-source.js";
export const isTableLine = (line: string): boolean => /^\s*\|/.test(line);
export const isSeparatorLine = separator;
export const findTable = tableAt;
export const splitRow = (line: string): string[] => rowCells(line).map(cell => line.slice(cell.from, cell.to).trim());
export const cellIndexAt = columnAt;
const cellOffset = contentOffset;

function tableRowContext(state: EditorState): { table: SyntaxNode; row: SyntaxNode; pos: number } | null {
  if (state.readOnly || state.selection.ranges.length !== 1) return null;
  const pos = state.selection.main.head;
  let row = syntaxTree(state).resolveInner(pos, pos === state.doc.length ? -1 : 1);
  if (row.name === "Table") row = syntaxTree(state).resolveInner(pos, -1);
  while (row.parent && row.parent.name !== "Table") row = row.parent;
  const table = row.parent;
  if (table?.name !== "Table" || !table.firstChild || pos > table.to) return null;
  return { table, row, pos };
}

function appendPaddedRow(view: EditorView, table: SyntaxNode, row: SyntaxNode, targetCol: number): void {
  const { state } = view;
  const header = state.sliceDoc(table.firstChild!.from, table.firstChild!.to);
  const cols = Math.max(1, splitRow(header).length);
  const last = state.doc.lineAt(table.to), current = state.doc.lineAt(row.from);
  const prefix = continuationPrefix(current.text.slice(0, row.from - current.from));
  const content = `|${"  |".repeat(cols)}`;
  const col = Math.max(0, Math.min(targetCol, cols - 1));
  view.dispatch({
    changes: { from: last.to, insert: `\n${prefix}${content}` },
    selection: { anchor: last.to + 1 + prefix.length + cellOffset(content, col) },
    scrollIntoView: true,
    userEvent: "input.table",
  });
}

/** Moves the cursor one cell forward (dir 1) or back (dir -1); false when not in a table. */
export function moveCell(view: EditorView, dir: 1 | -1): boolean {
  const ctx = tableRowContext(view.state);
  if (!ctx) return false;
  const { state } = view;
  const { table, row, pos } = ctx;
  if (row.name === "TableDelimiter") {
    if (dir > 0) {
      let next = row.nextSibling;
      while (next?.name === "TableDelimiter") next = next.nextSibling;
      if (!next) { appendPaddedRow(view, table, row, 0); return true; }
      const text = state.sliceDoc(next.from, next.to);
      view.dispatch({ selection: { anchor: next.from + cellOffset(text, 0) }, scrollIntoView: true });
      return true;
    }
    let previous = row.prevSibling;
    while (previous?.name === "TableDelimiter") previous = previous.prevSibling;
    if (!previous) return true;
    const text = state.sliceDoc(previous.from, previous.to);
    const cols = Math.max(1, splitRow(text).length);
    view.dispatch({ selection: { anchor: previous.from + cellOffset(text, cols - 1) }, scrollIntoView: true });
    return true;
  }
  const source = state.sliceDoc(row.from, row.to), cols = splitRow(source).length;
  const col = Math.min(cellIndexAt(source, pos - row.from), cols - 1);
  let target = row, targetCol = col + dir;
  if (targetCol >= cols) {
    let next = row.nextSibling;
    while (next?.name === "TableDelimiter") next = next.nextSibling;
    if (!next) { appendPaddedRow(view, table, row, 0); return true; }
    target = next; targetCol = 0;
  } else if (targetCol < 0) {
    let previous = row.prevSibling;
    while (previous?.name === "TableDelimiter") previous = previous.prevSibling;
    if (!previous) return true;
    target = previous; targetCol = splitRow(state.sliceDoc(target.from, target.to)).length - 1;
  }
  const text = state.sliceDoc(target.from, target.to);
  view.dispatch({ selection: { anchor: target.from + cellOffset(text, targetCol) }, scrollIntoView: true });
  return true;
}

/** Moves the cursor to the same column in the next row, or appends a padded row at the bottom. */
export function nextTableRow(view: EditorView): boolean {
  const ctx = tableRowContext(view.state);
  if (!ctx) return false;
  const { state } = view;
  const { table, row, pos } = ctx;
  const source = state.sliceDoc(row.from, row.to);
  const cols = Math.max(1, splitRow(source).length);
  const col = Math.min(cellIndexAt(source, pos - row.from), cols - 1);
  let next = row.nextSibling;
  while (next?.name === "TableDelimiter") next = next.nextSibling;
  if (!next) { appendPaddedRow(view, table, row, col); return true; }
  const text = state.sliceDoc(next.from, next.to);
  const nextCols = Math.max(1, splitRow(text).length);
  view.dispatch({ selection: { anchor: next.from + cellOffset(text, Math.min(col, nextCols - 1)) }, scrollIntoView: true });
  return true;
}

/** Inserts an inline `<br>` line break inside a table cell without splitting the Markdown row. */
export function insertTableBreak(view: EditorView): boolean {
  const ctx = tableRowContext(view.state);
  if (!ctx || ctx.row.name === "TableDelimiter") return false;
  const { from, to } = view.state.selection.main;
  view.dispatch({
    changes: { from, to, insert: "<br>" },
    selection: { anchor: from + 4 },
    scrollIntoView: true,
    userEvent: "input.table",
  });
  return true;
}

/** Table-aware Tab/Shift-Tab/Enter/Shift-Enter; falls through to the default keymap outside tables. */
export const tableKeymap = Prec.high(
  keymap.of([
    { key: "Tab", run: (v) => moveCell(v, 1) },
    { key: "Shift-Tab", run: (v) => moveCell(v, -1) },
    { key: "Enter", run: (v) => nextTableRow(v) },
    { key: "Shift-Enter", run: (v) => insertTableBreak(v) },
  ]),
);

export function tableFragment(source: string): string {
  return source.split("\n").map(line => line.slice(tableRowContentStart(line))).join("\n");
}

/** Rendered rows omit the delimiter row; map a clicked cell back to its source. */
export function cellSourceOffset(source: string, row: number, column: number): number {
  const lines = source.split("\n");
  const index = Math.min(row === 0 ? 0 : row + 1, lines.length - 1);
  const line = lines[index]!;
  const start = tableRowContentStart(line);
  return lines.slice(0, index).reduce((offset, line) => offset + line.length + 1, 0) + start + cellOffset(line.slice(start), column);
}
