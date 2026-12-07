import { expect, test } from "bun:test";
import { EditorState } from "@codemirror/state";
import { byteText, exactText, parseByteText } from "../src/renderer/byte-text";
import { editorText } from "../src/renderer/editor-text";
import { sourceSelection, sourceTransaction } from "../src/renderer/source-transaction";
import { blockEdit } from "../src/renderer/block-commands";

for (const eol of ["\n", "\r\n"]) test(`list transaction scales from 5k to 20k lines ${JSON.stringify(eol)}`, () => {
  const prepare = (lines: number) => {
    const source = "\uFEFF" + ("A line of plain text" + eol).repeat(lines);
    const parsed = parseByteText(source);
    const state = EditorState.create({ doc: parsed.text, selection: { anchor: 0, head: parsed.text.length }, extensions: [byteText.init(() => parsed.format), editorText] });
    const edit = blockEdit(source, sourceSelection(state), "bullet-list");
    expect(edit.changes).toHaveLength(lines);
    const spec = sourceTransaction(state, edit)!;
    expect(exactText(state.update(spec).state)).toBe("\uFEFF" + ("- A line of plain text" + eol).repeat(lines));
    return () => {
      const start = performance.now();
      sourceTransaction(state, edit);
      return performance.now() - start;
    };
  };
  const small = prepare(5_000), large = prepare(20_000);
  small(); large(); // Warm both sizes before measuring.
  const ratios: number[] = [];
  // Compare adjacent samples, alternating order so a GC pause or load spike does not favor one size.
  for (let i = 0; i < 9; i++) {
    if (i % 2 === 0) {
      const baseline = small();
      ratios.push(large() / baseline);
    } else {
      const expanded = large();
      ratios.push(expanded / small());
    }
  }
  const median = ratios.sort((a, b) => a - b)[4]!;
  console.log(`sourceTransaction ${JSON.stringify(eol)} median paired 4N/N=${median.toFixed(2)}`);
  expect(median).toBeLessThan(8);
}, 120_000);
