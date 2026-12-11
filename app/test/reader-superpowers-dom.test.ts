import { expect, test } from "bun:test";
import path from "node:path";
import { runDom } from "./dom-runner";

test("reader superpowers: smart table sorting, SVG lightbox & diagram actions, inline deletions & removal popover", async () => {
  expect(await runDom(path.join(import.meta.dir, "renderer/reader-superpowers.ts"), {})).toEqual({
    tableSort: true,
    svgLightbox: true,
    diagramActions: true,
    deletionMarks: true,
  });
}, 60_000);
