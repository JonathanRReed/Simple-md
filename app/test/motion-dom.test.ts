import { expect, test } from "bun:test";
import path from "node:path";
import { runDom } from "./dom-runner";

const entry = path.join(import.meta.dir, "renderer/motion.ts");
async function inputs() {
  return {
    html: await Bun.file(path.join(import.meta.dir, "../src/renderer/index.html")).text(),
    css: await Bun.file(path.join(import.meta.dir, "../src/renderer/style.css")).text() + await Bun.file(path.join(import.meta.dir, "../src/renderer/motion.css")).text(),
  };
}
for (const reduced of [false, true]) test(`chrome motion preserves documents and respects reduced motion ${reduced}`, async () => {
  expect(await runDom(entry, { ...await inputs(), reduced }, { media: [{ name: "prefers-reduced-motion", value: reduced ? "reduce" : "no-preference" }] })).toEqual({ startup: true, tabs: true, pill: true, sidebar: true, split: true, panels: true, off: true, reduced });
}, 60_000);
