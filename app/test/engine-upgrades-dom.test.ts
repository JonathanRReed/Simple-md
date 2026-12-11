import { expect, test } from "bun:test";
import path from "node:path";
import { runDom } from "./dom-runner";

test("engine upgrades: lightbox, find flags/count, live drag & footnotes, zen/vim escape, outline rail & findbar clearance", async () => {
  expect(await runDom(path.join(import.meta.dir, "renderer/engine-upgrades.ts"), {
    html: await Bun.file(path.join(import.meta.dir, "../src/renderer/index.html")).text(),
    css: await Bun.file(path.join(import.meta.dir, "../src/renderer/style.css")).text(),
  })).toEqual({ lightbox: true, find: true, live: true, zen: true, outline: true, findbar: true });
}, 60_000);
