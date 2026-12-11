import { expect, test } from "bun:test";
import { formatTable, tableEdit, tableAt, rowCells, type TableCommand } from "../src/renderer/table-source";
import { commandDefinition, writingCommand } from "../src/shared/commands";
import { applySourceChanges } from "../src/renderer/source-edit";
import { EditorState } from "@codemirror/state";
import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { ensureSyntaxTree } from "@codemirror/language";
import type { EditorView } from "@codemirror/view";
import { insertTableBreak, moveCell, nextTableRow } from "../src/renderer/tables";
function edit(text: string, command: TableCommand, at = text.indexOf("one")) {
  const result = tableEdit(text, { from: at, to: at }, command);
  return result ? { text: applySourceChanges(text, result.changes), selection: result.selection } : null;
}
for (const [eol, final, outside] of [["\n", "", false], ["\n", "\n", true], ["\r\n", "", true], ["\r\n", "\r\n", false]] as const) {
  const row = (a: string, b: string) => outside ? `|${a}|${b}|` : `${a}|${b}`;
  const header = row(" H  ", " B "), divider = row(" --- ", " :---: ");
  const one = row(" one ", " `a|b` "), two = row(" two  ", " x\\|y ");
  const text = [header, divider, one, two].join(eol) + final;
  test(`table edits preserve untouched cells ${JSON.stringify(eol)} final ${!!final} outside ${outside}`, () => {
    expect(edit(text, "row-up", text.indexOf("two"))?.text).toBe([header, divider, two, one].join(eol) + final);
    expect(edit(text, "row-down")?.text).toBe([header, divider, two, one].join(eol) + final);
    expect(edit(text, "delete-row")?.text).toBe([header, divider, two].join(eol) + final);
    expect(edit(text, "align-right")?.text).toBe([header, row(" ---: ", " :---: "), one, two].join(eol) + final);
    expect(edit(text, "align-left")?.text).toContain(row(" :--- ", " :---: "));
    expect(edit(text, "align-center")?.text).toContain(row(" :---: ", " :---: "));
    expect(edit(text, "align-none")?.text).toBe(text);
    for (const command of ["column-left", "column-right", "row-above", "row-below"] satisfies TableCommand[]) {
      const result = edit(text, command)!;
      expect(result.text).toContain("`a|b`"); expect(result.text).toContain("x\\|y");
      expect(result.text.endsWith(eol)).toBe(!!final);
      expect(result.selection.from).toBeGreaterThanOrEqual(0);
    }
    const deleted = edit(text, "delete-column")!.text;
    expect(deleted).toContain("`a|b`"); expect(deleted).toContain("x\\|y"); expect(deleted).not.toContain("one");
    expect(edit(text, "delete-row", header.length + eol.length + 2)).toBeNull();
    expect(edit(text, "row-up")?.text).toBe([one, divider, header, two].join(eol) + final);
  });
}
test("table lexer splits unescaped pipes, including in code spans", () => {
  const line = "a\\|b | ``a|`b`` | c\\\\|d";
  expect(rowCells(line).map(cell => line.slice(cell.from, cell.to).trim())).toEqual(["a\\|b", "``a", "`b``", "c\\\\", "d"]);
  expect(tableAt(["prose", "a | b", "--- | ---", "one | two"], 3)).toEqual({ start: 1, end: 3 });
  expect(edit("prose", "column-left", 0)).toBeNull();
});
test("insert table selects the first header and separates existing prose", () => {
  const result = edit("beforeafter", "insert-table", 6)!;
  expect(result.text).toBe("before\n\n| Header | Header |\n| --- | --- |\n|  |  |\n|  |  |\n\nafter");
  expect(result.text.slice(result.selection.from, result.selection.to)).toBe("Header");
});
test("deleting last column and last row keeps final newline state", () => {
  expect(edit("| H |\r\n| --- |\r\n| one |", "delete-column")?.text).toBe("");
  expect(edit("a | b\r\n--- | ---\r\none | two", "delete-row")?.text).toBe("a | b\r\n--- | ---");
});
test("pipe-less Tab/Shift-Tab navigate, skip delimiter and append", () => {
  const text = "a | b\n--- | ---\none | two";
  let state = EditorState.create({ doc: text, selection: { anchor: 0 }, extensions: [markdown({ base: markdownLanguage })] });
  ensureSyntaxTree(state, text.length, 1000);
  const view = { get state() { return state; }, dispatch(spec: Parameters<EditorState["update"]>[0]) { state = state.update(spec).state; } } as unknown as EditorView;
  for (const expected of ["b", "one", "two"]) { expect(moveCell(view, 1)).toBe(true); expect(state.sliceDoc(state.selection.main.head)).toStartWith(expected); }
  expect(moveCell(view, -1)).toBe(true); expect(state.sliceDoc(state.selection.main.head)).toStartWith("one");
  moveCell(view, 1); moveCell(view, 1);
  expect(state.doc.lines).toBe(4);
});

test("deleting the header promotes the first body row and preserves delimiter padding", () => {
  expect(edit("| H | B |\r\n| :--- | ---: |\r\n| one | two |\r\n| last | end |", "delete-row", 2)?.text).toBe("| one | two |\r\n| :--- | ---: |\r\n| last | end |");
  expect(edit("A | B\n--- | ---\none | two", "delete-column")?.text).toBe("| B|\n| ---|\n| two|");
});

test("header insertion and movement keep the delimiter in its structural position", () => {
  const text = "| H | B |\n| --- | --- |\n| one | two |";
  expect(edit(text, "row-above", 2)?.text).toBe("|  |  |\n| --- | --- |\n| H | B |\n| one | two |");
  expect(edit(text, "row-down", 2)?.text).toBe("| one | two |\n| --- | --- |\n| H | B |");
});

test("empty outside columns and new rows retain a valid number of cells in pipe-less tables", () => {
  const source = "A | B\n--- | ---\none | two";
  for (const command of ["row-above", "row-below"] satisfies TableCommand[]) {
    const next = edit(source, command)!;
    expect(next.text.split("\n").map(row => rowCells(row).length)).toEqual([2, 2, 2, 2]);
  }
  expect(edit(source, "column-left")!.text.split("\n").map(row => rowCells(row).length)).toEqual([3, 3, 3]);
  expect(edit(source, "column-right", source.indexOf("two"))!.text.split("\n").map(row => rowCells(row).length)).toEqual([3, 3, 3]);
});

test("removing the final table does not turn preceding separators into a final newline", () => {
  const text = "Intro\r\n\r\n| H |\r\n| --- |\r\n| one |";
  expect(edit(text, "delete-column")?.text).toBe("Intro");
});

test("quoted and list-contained table commands retain their containers", () => {
  const quote = "> | H | B |\r\n> | --- | --- |\r\n> | one | two |";
  expect(edit(quote, "align-right")?.text).toBe("> | H | B |\r\n> | ---: | --- |\r\n> | one | two |");
  expect(edit(quote, "row-below")?.text).toBe(quote + "\r\n> |  |  |");
  const list = "- A | B\n  --- | ---\n  one | two";
  expect(edit(list, "row-below")?.text).toBe(list + "\n  |  |  |");
  expect(edit(list, "delete-row")?.text).toBe("- A | B\n  --- | ---");
});
test("a following list with a pipe is outside table editing", () => {
  const source = "A | B\n--- | ---\none | two\n- Next | item";
  expect(edit(source, "column-right")?.text).toEndWith("\n- Next | item");
});
test("quoted table Tab uses parser rows and appends a quoted row", () => {
  const text = "> A | B\n> --- | ---\n> one | two";
  let state = EditorState.create({ doc: text, selection: { anchor: text.indexOf("one") }, extensions: [markdown({ base: markdownLanguage })] });
  ensureSyntaxTree(state, text.length, 1000);
  const view = { get state() { return state; }, dispatch(spec: Parameters<EditorState["update"]>[0]) { state = state.update(spec).state; } } as unknown as EditorView;
  expect(moveCell(view, 1)).toBe(true); expect(state.sliceDoc(state.selection.main.head)).toBe("two");
  expect(moveCell(view, 1)).toBe(true); expect(state.doc.toString()).toEndWith("\n> |  |  |");
});

test("Enter moves to same column in next row, skips delimiter, appends padded row, and Shift-Enter inserts <br>", () => {
  const text = "| H1 | H2 |\n| --- | --- |\n| a1 | b1 |\n| a2 | b2 |";
  let state = EditorState.create({ doc: text, selection: { anchor: text.indexOf("H2") }, extensions: [markdown({ base: markdownLanguage })] });
  ensureSyntaxTree(state, text.length, 1000);
  const view = { get state() { return state; }, dispatch(spec: Parameters<EditorState["update"]>[0]) { state = state.update(spec).state; ensureSyntaxTree(state, state.doc.length, 1000); } } as unknown as EditorView;

  // Enter from header col 1 skips delimiter and lands on b1
  expect(nextTableRow(view)).toBe(true);
  expect(state.sliceDoc(state.selection.main.head)).toStartWith("b1");

  // Enter from row 1 col 1 lands on b2
  expect(nextTableRow(view)).toBe(true);
  expect(state.sliceDoc(state.selection.main.head)).toStartWith("b2");

  // Enter from bottom row appends a padded row and places caret in col 1
  expect(nextTableRow(view)).toBe(true);
  expect(state.doc.lines).toBe(5);
  expect(state.doc.line(5).text).toBe("|  |  |");
  const head = state.selection.main.head;
  expect(head).toBe(state.doc.line(5).from + 5);

  // Shift-Enter inserts <br> inside the cell
  expect(insertTableBreak(view)).toBe(true);
  expect(state.doc.line(5).text).toBe("|  | <br> |");
});

test("Tab and Shift-Tab starting on delimiter row skip directly to body or header", () => {
  const text = "| H1 | H2 |\n| --- | --- |\n| a1 | b1 |";
  let state = EditorState.create({ doc: text, selection: { anchor: text.indexOf("---") }, extensions: [markdown({ base: markdownLanguage })] });
  ensureSyntaxTree(state, text.length, 1000);
  const view = { get state() { return state; }, dispatch(spec: Parameters<EditorState["update"]>[0]) { state = state.update(spec).state; } } as unknown as EditorView;
  expect(moveCell(view, 1)).toBe(true);
  expect(state.sliceDoc(state.selection.main.head)).toStartWith("a1");

  state = EditorState.create({ doc: text, selection: { anchor: text.indexOf("---") }, extensions: [markdown({ base: markdownLanguage })] });
  ensureSyntaxTree(state, text.length, 1000);
  expect(moveCell(view, -1)).toBe(true);
  expect(state.sliceDoc(state.selection.main.head)).toStartWith("H2");
});

test("delete-row preserves column index and column-left/right keep caret in the added column", () => {
  const text = "| H1 | H2 |\n| --- | --- |\n| one | two |\n| three | four |";
  const delMiddle = edit(text, "delete-row", text.indexOf("two"))!;
  expect(delMiddle.text.slice(delMiddle.selection.from)).toStartWith("four");

  const delLast = edit(text, "delete-row", text.indexOf("four"))!;
  expect(delLast.text.slice(delLast.selection.from)).toStartWith("two");

  const colLeft = edit(text, "column-left", text.indexOf("two"))!;
  expect(colLeft.text.split("\n")[2]).toBe("| one |  | two |");
  expect(colLeft.text.slice(colLeft.selection.from - 1, colLeft.selection.from + 2)).toBe("  |");

  const colRight = edit(text, "column-right", text.indexOf("one"))!;
  expect(colRight.text.split("\n")[2]).toBe("| one |  | two |");
  expect(colRight.text.slice(colRight.selection.from - 1, colRight.selection.from + 2)).toBe("  |");
});

test("formatTable pads columns, preserves alignments, escaped pipes, code spans, prefixes, endings, and caret", () => {
  const raw = [
    "| Name | AlignL | AlignC | AlignR |",
    "|---|:---|:---:|---:|",
    "| a\\|b | `x|y` | ``m|`n`` | 12 |",
    "| longer | short | ok | 99999 |",
  ].join("\n");
  const caretAt = raw.indexOf("short") + 2; // at 'o' in "short"
  const formatted = formatTable(raw, { from: caretAt, to: caretAt })!;
  const next = applySourceChanges(raw, formatted.changes);
  expect(next).toBe([
    "| Name   | AlignL | AlignC   | AlignR |",
    "| ------ | :----- | :------: | -----: |",
    "| a\\|b   | `x|y`  | ``m|`n`` | 12     |",
    "| longer | short  | ok       | 99999  |",
  ].join("\n"));
  // Caret stays in the same logical row, column, and character offset ("ort" from "short")
  expect(next.slice(formatted.selection.from, formatted.selection.from + 3)).toBe("ort");
  expect(formatted.selection.from).toBe(formatted.selection.to);

  // Already-formatted table produces zero changes
  const again = formatTable(next, formatted.selection)!;
  expect(again.changes).toEqual([]);

  // Preserves minimum alignment markers (:---, :---:, ---:, ---) on narrow columns
  const narrow = "| A | B | C | D |\n|---|:---|:---:|---:|\n| 1 | 2 | 3 | 4 |";
  const narrowNext = applySourceChanges(narrow, formatTable(narrow, { from: 2, to: 2 })!.changes);
  expect(narrowNext).toBe([
    "| A   | B    | C     | D    |",
    "| --- | :--- | :---: | ---: |",
    "| 1   | 2    | 3     | 4    |",
  ].join("\n"));

  // Preserves blockquote prefix, CRLF endings, and final newline state
  const quoted = "> | h | long header |\r\n> |---|:---:|\r\n> | x | y |\r\n";
  const quotedPos = quoted.indexOf("y");
  const quotedEdit = formatTable(quoted, { from: quotedPos, to: quotedPos })!;
  const quotedNext = applySourceChanges(quoted, quotedEdit.changes);
  expect(quotedNext).toBe("> | h   | long header |\r\n> | --- | :---------: |\r\n> | x   | y           |\r\n");
  expect(quotedNext[quotedEdit.selection.from]).toBe("y");

  // Command definition is registered for palette & Format > Table
  const def = commandDefinition("table-format");
  expect(def).toEqual({ id: "table-format", label: "Format Table", table: true });
  expect(writingCommand("table-format")).toBe(true);
});
