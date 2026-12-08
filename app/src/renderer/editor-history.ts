import { type ChangeSet, EditorState } from "@codemirror/state";
import { history, historyField } from "@codemirror/commands";
import { foldState } from "@codemirror/language";
import { byteText } from "./byte-text.js";
import { mdxRangesField } from "./mdx-syntax.js";

const HISTORY_BUDGET_BYTES = 2_000_000;
export const MAX_HISTORY_DEPTH = 1_000;
export const writingHistory = () => history({ minDepth: MAX_HISTORY_DEPTH });

function trimHistory(branch: unknown[], budget: number): unknown[] {
  let start = branch.length;
  while (start > 0) {
    const event = branch[start - 1] as { changes?: ChangeSet };
    let bytes = 128;
    event.changes?.iterChangedRanges((from, to, insertFrom, insertTo) => {
      bytes += 32 + 2 * (to - from + insertTo - insertFrom);
    }, true);
    if (bytes > budget && start < branch.length) break;
    budget -= bytes;
    start--;
  }
  return start ? branch.slice(start) : branch;
}

export function retainEditorState(state: EditorState): EditorState {
  let retained = state.field(historyField);
  // Preserve the history prototype and its original events. JSON drops byte-format effects.
  if (!retained || typeof retained !== "object" || !("done" in retained) || !Array.isArray(retained.done) || !("undone" in retained) || !Array.isArray(retained.undone)) throw new Error("Unsupported CodeMirror history state.");
  const done = trimHistory(retained.done, retained.undone.length ? HISTORY_BUDGET_BYTES / 2 : HISTORY_BUDGET_BYTES);
  const undone = trimHistory(retained.undone, retained.done.length ? HISTORY_BUDGET_BYTES / 2 : HISTORY_BUDGET_BYTES);
  if (done !== retained.done || undone !== retained.undone) {
    retained = Object.assign(Object.create(Object.getPrototypeOf(retained)), retained, { done, undone });
  }
  const savedBytes = state.field(byteText);
  // Folds and MDX ranges are positions in this exact text, kept current through every edit.
  // A tab that comes back gets them as they were, not none and not ranges parsed from older text.
  const folds = state.field(foldState, false), mdx = state.field(mdxRangesField, false);
  return EditorState.create({
    doc: state.doc, selection: state.selection,
    extensions: [writingHistory(), byteText.init(() => savedBytes), historyField.init(() => retained), ...(folds?.size ? [foldState.init(() => folds)] : []), ...(mdx ? [mdxRangesField.init(() => mdx)] : [])],
  });
}
