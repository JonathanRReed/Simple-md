import { expect, test } from "bun:test";
import path from "node:path";
import { renderBlocks } from "../src/main/markdown";
import { IncrementalBlocks } from "../src/main/incremental-blocks";
import { calculateBlockChanges } from "../src/main/block-changes";
import { runDom } from "./dom-runner";

test("a reload holds the passage being read, and Next Change shows the changed list item", async () => {
  const paragraphs = Array.from({ length: 80 }, (_, i) => `Paragraph ${i} with enough words to fill a line or two of the reading column.`);
  const inserted = Array.from({ length: 30 }, (_, i) => `Inserted ${i} above the passage by another program.`);
  const versions = {
    original: paragraphs.join("\n\n") + "\n",
    inserted: [...paragraphs.slice(0, 5), ...inserted, ...paragraphs.slice(5)].join("\n\n") + "\n",
    replaced: [...paragraphs.slice(0, 5), ...inserted.slice(0, 10), ...paragraphs.slice(5, 40), "Rewritten passage that used to be forty.", ...paragraphs.slice(41)].join("\n\n") + "\n",
    unrelated: Array.from({ length: 80 }, (_, i) => `Unrelated ${i} text that shares nothing with the document before it.`).join("\n\n") + "\n",
  };
  const list = "- first\n- second\n- third\n\nAfter\n", changed = list.replace("second", "second, changed");
  const file = "/tmp/note.md";
  const swapped = [...paragraphs];
  [swapped[40], swapped[41]] = [paragraphs[41]!, paragraphs[40]!];
  const rendered = Object.fromEntries(await Promise.all(Object.entries(versions).map(async ([name, text]) => [name, { text, rendered: await renderBlocks(text, file) }])));
  const incremental = new IncrementalBlocks();
  incremental.seed(versions.original, rendered.original!.rendered);
  const moved = swapped.join("\n\n") + "\n";
  rendered.swapped = { text: moved, rendered: (await incremental.render(moved, file)).result };
  const text = "Keep the **nightly** build. Remove this step. Ship on Friday.\r\n";
  const changedText = "Keep the **weekly** build. Ship on Monday.\r\n";
  expect(await runDom(path.join(import.meta.dir, "renderer/reading-anchor.ts"), {
    html: await Bun.file(path.join(import.meta.dir, "../src/renderer/index.html")).text(),
    css: await Bun.file(path.join(import.meta.dir, "../src/renderer/style.css")).text(),
    versions: rendered,
    list: { text: list, changed, rendered: await renderBlocks(list, file), updated: await renderBlocks(changed, file), line: 1 },
    words: { text, changed: changedText, rendered: await renderBlocks(text, file), updated: await renderBlocks(changedText, file),
      changes: await calculateBlockChanges(text, changedText, file) },
  }, { focus: true })).toEqual({ heldAboveInsert: true, heldBySurvivor: true, topStays: true, fullRewriteKeepsOffset: true, followedSwappedPassage: true, nextChangeItem: true, focusKept: true, readWords: true, editorWords: true });
}, 120_000);
