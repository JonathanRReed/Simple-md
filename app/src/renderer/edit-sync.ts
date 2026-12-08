import { MAX_EDIT_CHANGES, type DocumentEdit, type TextChange } from "../shared/document-edit.js";
import type { RevisionId } from "../shared/types.js";

const EDIT_ACK_MS = 1000;
const NO_ACK = Symbol("edit not acknowledged");

export async function publishEdit(
  send: (change: DocumentEdit) => Promise<boolean>,
  text: string,
  baseRevision: RevisionId,
  changes: readonly TextChange[] | undefined,
  current: () => boolean,
): Promise<boolean> {
  const delta = changes?.length && changes.length <= MAX_EDIT_CHANGES ? { baseRevision, changes } : undefined;
  const acknowledge = async (change: DocumentEdit) => {
    let timer: ReturnType<typeof setTimeout> | undefined;
    const deadline = new Promise<typeof NO_ACK>(resolve => { timer = setTimeout(() => resolve(NO_ACK), EDIT_ACK_MS); });
    try {
      const reply = await Promise.race([send(change), deadline]);
      return reply === NO_ACK ? undefined : reply !== false;
    } catch { return undefined; }
    finally { clearTimeout(timer); }
  };
  const accepted = await acknowledge(delta ?? text);
  if (accepted) return true;
  if (!current() || !delta && accepted === false) return false;
  return (await acknowledge(text)) === true;
}
