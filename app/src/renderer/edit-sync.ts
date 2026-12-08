import { MAX_EDIT_CHANGES, type DocumentEdit, type TextChange } from "../shared/document-edit.js";
import type { RevisionId } from "../shared/types.js";

export async function publishEdit(
  send: (change: DocumentEdit) => Promise<boolean>,
  text: string,
  baseRevision: RevisionId,
  changes: readonly TextChange[] | undefined,
  current: () => boolean,
): Promise<boolean> {
  const delta = changes?.length && changes.length <= MAX_EDIT_CHANGES ? { baseRevision, changes } : undefined;
  if (delta) {
    try { if (await send(delta) !== false) return true; }
    catch { /* Recover with the complete source when the edit wasn't acknowledged. */ }
  }
  if (!current()) return false;
  try { return await send(text) !== false; }
  catch { return false; }
}
