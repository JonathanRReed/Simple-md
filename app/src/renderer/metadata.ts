import { type EditorState, StateField } from "@codemirror/state";

/**
 * The one place the editor decides where a document's leading YAML block ends.
 * Live preview, the muted metadata lines, folding, the outline, paste classification and reference
 * definitions all read it, so they agree for a block of any length.
 *
 * The block opens on line 1 with `---` and closes on the first line from line 3 on that is `---` or `...`
 * (YAML's document end). Trailing spaces and tabs on either line are allowed. Positions are editor positions: the byte order mark and the
 * original line endings never enter the editor text, so they cannot move the boundary.
 */
interface Metadata {
  /** First position after the block, including the line break after its closing line. 0 when there is none. */
  end: number;
  /** Line 1 opens a block that nothing closes yet. Any later closing line would complete it. */
  open: boolean;
}
const OPENING = /^---[ \t]*$/, CLOSING = /^(?:---|\.\.\.)[ \t]*$/;
const NONE: Metadata = { end: 0, open: false };

function scan(doc: EditorState["doc"]): Metadata {
  if (!OPENING.test(doc.line(1).text)) return NONE;
  for (let n = 3; n <= doc.lines; n++) {
    const line = doc.line(n);
    if (CLOSING.test(line.text)) return { end: n < doc.lines ? line.to + 1 : line.to, open: false };
  }
  return { end: 0, open: true };
}

/** Kept current without reading the document again on ordinary keystrokes. */
export const metadataField = StateField.define<Metadata>({
  create: state => scan(state.doc),
  update(value, tr) {
    if (!tr.docChanged) return value;
    let first = Infinity, closes = false;
    tr.changes.iterChangedRanges((fromA, _toA, fromB, toB) => {
      first = Math.min(first, fromA);
      // Only an unclosed block cares about lines far from the top: one of them may now close it.
      if (value.open && !closes) for (let n = tr.newDoc.lineAt(fromB).number, last = tr.newDoc.lineAt(toB).number; n <= last; n++) {
        if (CLOSING.test(tr.newDoc.line(n).text)) { closes = true; break; }
      }
    });
    // An edit after a closed block cannot move it, unless the block ends the document with no line break after it.
    if (value.end && first >= value.end && tr.startState.doc.sliceString(value.end - 1, value.end) === "\n") return value;
    if (!value.end && first > tr.startState.doc.line(1).to && !closes) return value;
    // A new object, even for the same end: the lines inside the block may have changed.
    return scan(tr.newDoc);
  },
});

export function metadataEnd(state: EditorState): number {
  return (state.field(metadataField, false) ?? scan(state.doc)).end;
}

/** The fold range of the block: from the end of its first line to the end of its closing line. */
export function metadataFold(state: EditorState): { from: number; to: number } | null {
  const end = metadataEnd(state);
  if (!end) return null;
  return { from: state.doc.line(1).to, to: state.doc.lineAt(end - 1).to };
}
