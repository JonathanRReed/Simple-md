import { expect, test } from "bun:test";
import { EditorState } from "@codemirror/state";
import { history, undo, redo } from "@codemirror/commands";
import { byteText, exactText, parseByteText } from "../src/renderer/byte-text";
import { editorText } from "../src/renderer/editor-text";
import { publishEdit } from "../src/renderer/edit-sync";
import { DocumentSession } from "../src/main/document-session";
import { makeDocumentId, makeRevisionId } from "../src/shared/types";

for (const source of ["\uFEFFone\r\ntwo\r\nthree\r\n", "one\rtwo\nthree\r\nfour\n"]) {
  test(`editor changes reproduce the exact source in main for ${JSON.stringify(source)}`, async () => {
    const parsed = parseByteText(source);
    let state = EditorState.create({ doc: parsed.text, extensions: [history(), byteText.init(() => parsed.format), editorText] });
    let seed = 91;
    const rand = (n: number) => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed % n; };
    const doc = new DocumentSession(makeDocumentId(1), null, source);
    const check = async (before: EditorState) => {
      const update = state.field(editorText);
      expect(update.text).toBe(exactText(state));
      if (before.field(editorText) === update) return;
      const base = doc.revisionId, revision = makeRevisionId(base + 1);
      expect(await publishEdit(async edit => {
        expect(typeof edit === "string").toBe(update.changes === undefined);
        return typeof edit === "string" ? doc.edit(edit, revision) : doc.editDelta(edit, revision);
      },
        update.text, base, update.changes, () => true)).toBe(true);
      expect(doc.text).toBe(update.text);
    };
    const target = { get state() { return state; }, dispatch(tr: import("@codemirror/state").Transaction) { state = tr.state; } };
    const inserts = ["x", "\n", "😀", "a\nb\nc", ""];
    for (let i = 0; i < 600; i++) {
      const from = rand(state.doc.length + 1);
      const to = Math.min(state.doc.length, from + rand(5));
      const changes = [{ from, to, insert: inserts[rand(inserts.length)]! }];
      if (i % 5 === 0 && to < state.doc.length) changes.push({ from: to + 1, to: to + 1, insert: "next\nline" });
      const before = state;
      state = state.update({ changes }).state;
      await check(before);
      if (i % 13 === 0) {
        const edited = state;
        undo(target); await check(edited);
        const undone = state;
        redo(target); await check(undone);
      }
    }
  });
}
