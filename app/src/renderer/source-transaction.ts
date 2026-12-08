import { EditorSelection, type EditorState, type Text, type TransactionSpec } from "@codemirror/state";
import { isolateHistory } from "@codemirror/commands";
import { byteText, parseByteText, restoreByteText } from "./byte-text.js";
import { editorText } from "./editor-text.js";
import { applySourceChanges, preserveFinalNewline, type SourceEdit, type SourceOffset, type SourceSelection } from "./source-edit.js";

declare const editorPos: unique symbol;
export type EditorPos = number & { readonly [editorPos]: true };

export function editorLineStart(doc: Text, line: number): EditorPos {
  return doc.line(Math.max(1, Math.min(doc.lines, line))).from as EditorPos;
}

export function sourcePosition(state: EditorState, position: EditorPos): SourceOffset {
  const value = state.field(editorText), line = state.doc.lineAt(position).number;
  return (position + state.field(byteText).bom.length + value.offsets.line(line).from - (line - 1)) as SourceOffset;
}
export function sourceSelection(state: EditorState): SourceSelection<SourceOffset> {
  const range = state.selection.main;
  return { from: sourcePosition(state, range.from as EditorPos), to: sourcePosition(state, range.to as EditorPos) };
}
// Call in source order. Each source byte is visited at most once.
function normalizedPositions(text: string) {
  let at = text.startsWith("\uFEFF") ? 1 : 0, removed = at;
  return (position: SourceOffset): EditorPos => {
    while (at < position) {
      if (text[at] === "\n" && text[at - 1] === "\r") removed++;
      at++;
    }
    return Math.max(0, position - removed) as EditorPos;
  };
}
export function sourceTransaction(state: EditorState, edit: SourceEdit | null): TransactionSpec | null {
  if (!edit || !edit.changes.length || state.readOnly) return null;
  const source = state.field(editorText).text;
  edit = preserveFinalNewline(source, edit);
  const next = applySourceChanges(source, edit.changes);
  if (next === source) return null;
  const normalized = parseByteText(next);
  const sourceAt = normalizedPositions(source), nextAt = normalizedPositions(next);
  return {
    changes: edit.changes.map(change => ({ from: sourceAt(change.from as SourceOffset), to: sourceAt(change.to as SourceOffset), insert: parseByteText(change.insert).text })),
    selection: EditorSelection.range(nextAt(edit.selection.from as SourceOffset), nextAt(edit.selection.to as SourceOffset)),
    effects: restoreByteText.of(normalized.format),
    annotations: isolateHistory.of("full"),
    userEvent: "input.format",
    scrollIntoView: true,
  };
}
