import type { RevisionId } from "./types.js";

/** Offsets count UTF-16 code units in the exact source, including BOM and CRLF. */
export type TextChange = { from: number; to: number; insert: string };
export type DocumentEdit = string | { baseRevision: RevisionId; baseLength: number; changes: readonly TextChange[] };
export const MAX_EDIT_CHANGES = 128;
