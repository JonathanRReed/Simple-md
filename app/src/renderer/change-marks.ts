import { StateEffect, StateField, type Text } from "@codemirror/state";
import { Decoration, EditorView, WidgetType, type DecorationSet } from "@codemirror/view";
import type { BlockChanges } from "../shared/change-highlights.js";
import { removalMark } from "./read-change-marks.js";

class RemovedText extends WidgetType {
  constructor(readonly text: string, readonly previous = false) { super(); }
  eq(other: RemovedText): boolean { return this.text === other.text && this.previous === other.previous; }
  toDOM(): HTMLElement { return removalMark(this.text, this.previous); }
}

export const setChangeMarks = StateEffect.define<BlockChanges>();
function decorations(doc: Text, changes: BlockChanges): DecorationSet {
  const marks = [];
  const detailed = new Set(changes.words?.map(({ range }) => range[0]));
  for (const [start, end] of changes.changed) {
    if (detailed.has(start)) continue;
    for (let line = start; line < Math.min(end, doc.lines); line++) marks.push(Decoration.line({ class: "change-highlight" }).range(doc.line(line + 1).from));
  }
  for (const line of changes.deleted) marks.push(Decoration.line({ class: line >= doc.lines ? "change-deleted-after" : "change-deleted-before" }).range(doc.line(Math.min(line + 1, doc.lines)).from));
  for (const { range: [line, end], edits } of changes.words ?? []) {
    if (end > doc.lines || line >= end) continue;
    const start = doc.line(line + 1).from, limit = doc.line(end).to;
    for (const { from, to, removed } of edits) {
      if (start + to > limit) continue;
      if (from < to) marks.push(Decoration.mark({ class: "change-word" }).range(start + from, start + to));
      if (removed) marks.push(Decoration.widget({ widget: new RemovedText(removed), side: -1 }).range(start + from));
    }
  }
  for (const { line, text, block } of changes.removed ?? []) {
    const pos = line < doc.lines ? doc.line(line + 1).from : doc.length;
    marks.push(Decoration.widget({ widget: new RemovedText(text, !block), side: -1 }).range(pos));
  }
  return Decoration.set(marks, true);
}
export const changeMarks = StateField.define<DecorationSet>({
  create: () => Decoration.none,
  update(value, transaction) {
    value = value.map(transaction.changes);
    for (const effect of transaction.effects) if (effect.is(setChangeMarks)) value = decorations(transaction.state.doc, effect.value);
    return value;
  },
  provide: field => EditorView.decorations.from(field),
});
