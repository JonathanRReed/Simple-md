import { expect, test } from "bun:test";
import path from "node:path";
import { runDom } from "./dom-runner";

test("visual polish, conflict diffing, picker, find, welcome, tabs, folder files and settings feel responsive", async () => {
  const result = await runDom(path.join(import.meta.dir, "renderer/product-feel.ts"), {
    html: await Bun.file(path.join(import.meta.dir, "../src/renderer/index.html")).text(),
    css: await Bun.file(path.join(import.meta.dir, "../src/renderer/style.css")).text()
      + "\n" + await Bun.file(path.join(import.meta.dir, "../src/renderer/motion.css")).text(),
    settingsHtml: await Bun.file(path.join(import.meta.dir, "../src/renderer/settings.html")).text(),
  });
  expect(result).toEqual({
    toast: true,
    conflict: true,
    picker: true,
    find: true,
    welcome: true,
    tabs: true,
    folder: true,
    settings: true,
  });
}, 60_000);
