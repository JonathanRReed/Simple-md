import { MAX_EDIT_CHANGES, type DocumentEdit, type TextChange } from "../shared/document-edit.js";
import type { RevisionId } from "../shared/types.js";

export async function publishEdit(
  send: (change: DocumentEdit) => Promise<boolean>,
  text: string,
  baseRevision: RevisionId,
  changes: readonly TextChange[] | undefined,
  current: () => boolean,
): Promise<boolean> {
  const delta = changes?.length && changes.length <= MAX_EDIT_CHANGES
    ? { baseRevision, baseLength: changes.reduce((length, { from, to, insert }) => length + to - from - insert.length, text.length), changes }
    : undefined;
  // No deadline: main always replies or rejects, and a busy main applies edits in the order they were sent.
  const accepts = async (change: DocumentEdit) => {
    try { return (await send(change)) !== false; }
    catch { return false; }
  };
  if (await accepts(delta ?? text)) return true;
  // A refused delta is recovered with the whole text, unless a newer edit is already on its way.
  return !!delta && current() && accepts(text);
}
