import { expect, test } from "bun:test";
import path from "node:path";
import { renderBlocks } from "../src/main/markdown";
import { runDom } from "./dom-runner";

const text = "# Title\n\n" + Array.from({ length: 160 }, (_, i) => `Paragraph ${i}.\n\n`).join("");
// One Electron process serves both tests.
const result = (async () => runDom(path.join(import.meta.dir, "renderer/editor-restore.ts"), {
  text, rendered: await renderBlocks(text, "/tmp/restore.md"),
  html: await Bun.file(path.join(import.meta.dir, "../src/renderer/index.html")).text(),
  css: await Bun.file(path.join(import.meta.dir, "../src/renderer/style.css")).text(),
}))();
result.catch(() => undefined);

test("Source entry preserves scrolling after the first editor measurement", async () => {
  expect(await result).toMatchObject({ measured: true, scrolled: true });
}, 60_000);

test("a tab that comes back keeps its folds and has MDX ranges for its current text", async () => {
  expect((await result).tabReturn).toEqual({ text: true, fold: true, rangesOnCurrentText: true, reparsed: true, newTagFound: true });
}, 60_000);
