import { expect, test } from "bun:test";
import path from "node:path";
import { renderBlocks } from "../src/main/markdown";
import { runDom } from "./dom-runner";

test("folder files switch in place without losing unsaved text, and can be turned off", async () => {
  const renderer = path.join(import.meta.dir, "../src/renderer");
  expect(await runDom(path.join(import.meta.dir, "renderer/folder-files.ts"), {
    rendered: await renderBlocks("# Notes\n\nA paragraph.\n", "/work/docs/a.md"),
    html: await Bun.file(path.join(renderer, "index.html")).text(),
    css: await Bun.file(path.join(renderer, "style.css")).text() + await Bun.file(path.join(renderer, "motion.css")).text(),
  }, { focus: true })).toEqual({ listing: true, inPlace: true, unsaved: true, newTab: true, openTab: true, keyboard: true, topTabs: true, off: true });
}, 60_000);
