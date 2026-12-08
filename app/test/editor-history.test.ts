import { expect, test } from "bun:test";
import { EditorState } from "@codemirror/state";
import { history, isolateHistory, redo, undo, undoDepth } from "@codemirror/commands";
import { byteText, exactText, parseByteText } from "../src/renderer/byte-text";
import { codeFolding, foldEffect, foldState, foldedRanges } from "@codemirror/language";
import { retainEditorState, writingHistory } from "../src/renderer/editor-history";
import { getMdxRanges, mdxRangesField, mdxSyntax } from "../src/renderer/mdx-syntax";
import { findMdxRanges } from "../src/shared/mdx-ranges";

function initial(text: string) {
  const parsed = parseByteText(text);
  return EditorState.create({ doc: parsed.text, extensions: [writingHistory(), byteText.init(() => parsed.format)] });
}
test("tab snapshots retain history and byte format without serializing the document", () => {
  let state = initial("\uFEFFone\r\ntwo\rthree\n");
  state = state.update({ changes: { from: 0, insert: "x" } }).state;
  state.toJSON = () => { throw new Error("Snapshot serialized the document"); };
  let restored = retainEditorState(state);
  expect(restored.doc).toBe(state.doc);
  const target = { get state() { return restored; }, dispatch(tr: import("@codemirror/state").Transaction) { restored = tr.state; } };
  expect(undo(target)).toBe(true); expect(exactText(restored)).toBe("\uFEFFone\r\ntwo\rthree\n");
  expect(redo(target)).toBe(true); expect(exactText(restored)).toBe(exactText(state));
});
test("large histories keep the newest events instead of losing every undo", () => {
  let state = initial("\uFEFFstart\r\n");
  const chunk = "x".repeat(25_000);
  for (let i = 0; i < 80; i++) state = state.update({ changes: { from: state.doc.length, insert: chunk }, annotations: isolateHistory.of("full") }).state;
  let restored = retainEditorState(state);
  const depth = undoDepth(restored);
  expect(depth).toBeGreaterThan(1);
  expect(depth).toBeLessThan(80);
  const target = { get state() { return restored; }, dispatch(tr: import("@codemirror/state").Transaction) { restored = tr.state; } };
  for (let i = 0; i < depth; i++) expect(undo(target)).toBe(true);
  expect(undo(target)).toBe(false);
  expect(exactText(restored)).toBe("\uFEFFstart\r\n" + chunk.repeat(80 - depth));
  expect(redo(target)).toBe(true);
});
test("history containing a multi-megabyte deletion keeps undo and redo", () => {
  const original = "\uFEFFstart\r\n" + "x".repeat(2_100_000);
  let state = initial(original);
  state = state.update({ changes: { from: 6, to: state.doc.length }, annotations: isolateHistory.of("full") }).state;
  let restored = retainEditorState(state);
  expect(undoDepth(restored)).toBe(1);
  const target = { get state() { return restored; }, dispatch(tr: import("@codemirror/state").Transaction) { restored = tr.state; } };
  expect(undo(target)).toBe(true); expect(exactText(restored)).toBe(original);
  expect(redo(target)).toBe(true); expect(exactText(restored)).toBe(exactText(state));
});

test("tab snapshots retain folds and MDX ranges mapped to the current text", () => {
  const text = "# One\n\nBody.\n\n<Card />\n\n# Two\n";
  let state = EditorState.create({ doc: text, extensions: [history(), byteText.init(() => parseByteText(text).format), codeFolding(), mdxSyntax([...findMdxRanges(text)])] });
  expect(retainEditorState(state).field(foldState, false)).toBeUndefined();
  state = state.update({ effects: foldEffect.of({ from: 5, to: 12 }) }).state;
  state = state.update({ changes: { from: 0, insert: "New line\n\n" } }).state;
  const retained = retainEditorState(state);
  expect(retained.doc).toBe(state.doc);
  const fold = retained.field(foldState).iter();
  expect([fold.from, fold.to]).toEqual([15, 22]);
  expect(retained.field(mdxRangesField)).toBe(state.field(mdxRangesField));
  // A new editor state built from the snapshot, as createEditor builds it.
  const restored = EditorState.create({ doc: retained.doc, extensions: [codeFolding(), foldState.init(() => retained.field(foldState)), mdxSyntax(retained.field(mdxRangesField).ranges)] });
  expect(foldedRanges(restored).iter().from).toBe(15);
  const card = getMdxRanges(restored)[0]!;
  expect(restored.sliceDoc(card.start, card.end)).toBe("<Card />");
});

test("tab snapshots keep more than 100 small writing actions and their redo", () => {
  let state = initial("Start");
  for (let i = 0; i < 250; i++) state = state.update({ changes: { from: state.doc.length, insert: " word" }, annotations: isolateHistory.of("full") }).state;
  let restored = retainEditorState(state);
  expect(undoDepth(restored)).toBe(250);
  const target = { get state() { return restored; }, dispatch(tr: import("@codemirror/state").Transaction) { restored = tr.state; } };
  for (let i = 0; i < 250; i++) expect(undo(target)).toBe(true);
  expect(exactText(restored)).toBe("Start");
  expect(redo(target)).toBe(true);
});
