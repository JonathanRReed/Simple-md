export interface WordEdit {
  // UTF-16 offsets into block source with LF line endings and no BOM.
  from: number;
  to: number;
  removed?: string;
}
export interface WordChanges {
  range: [number, number];
  edits: WordEdit[];
}

/** Line ranges are zero-based and end-exclusive, like RenderedBlock. */
export interface BlockChanges {
  changed: [number, number][];
  deleted: number[];
  words?: WordChanges[];
  removed?: { line: number; text: string; block?: true }[];
  note?: string;
}
export type ChangeBaseline = { kind: "watch" | "head"; text: string };
export type GitChangesStatus = { available: true; active: boolean } | { available: false; reason: string };

export function isBlockChanges(value: unknown): value is BlockChanges {
  const line = (n: unknown): n is number => typeof n === "number" && Number.isSafeInteger(n) && n >= 0;
  const range = (r: unknown): r is [number, number] => Array.isArray(r) && r.length === 2 && line(r[0]) && line(r[1]) && r[1] >= r[0];
  const word = (edit: unknown): edit is WordEdit => !!edit && typeof edit === "object" &&
    "from" in edit && "to" in edit && line(edit.from) && line(edit.to) && edit.from <= edit.to &&
    (!("removed" in edit) || typeof edit.removed === "string");
  return typeof value === "object" && value !== null && "changed" in value && Array.isArray(value.changed) &&
    value.changed.every(range) &&
    (!("words" in value) || Array.isArray(value.words) && value.words.every(block => !!block && range(block.range) &&
      Array.isArray(block.edits) && block.edits.every(word))) &&
    (!("removed" in value) || Array.isArray(value.removed) && value.removed.every(span => !!span && line(span.line) &&
      typeof span.text === "string" && (span.block === undefined || span.block === true))) &&
    (!("note" in value) || typeof value.note === "string") &&
    "deleted" in value && Array.isArray(value.deleted) && value.deleted.every(line);
}

export interface HighlightState {
  kind: ChangeBaseline["kind"] | null;
  generation: number;
  changes: BlockChanges;
}

export const MAX_CHANGE_BYTES = 2 * 1024 * 1024;
export const CHANGE_SIZE_NOTE = "Change highlights are off above 2 MB.";
