import { expect, test } from "bun:test";
import path from "node:path";
import { runDom } from "./dom-runner";

const results = runDom(path.join(import.meta.dir, "renderer/editing.ts"), {
  html: await Bun.file(path.join(import.meta.dir, "../src/renderer/index.html")).text(),
  css: await Bun.file(path.join(import.meta.dir, "../src/renderer/style.css")).text(),
}) as Promise<Record<string, unknown>>;

test("Vim normal-mode keys never edit the file and insert mode keeps the Markdown keymap", async () => {
  const unchanged = { Enter: true, Backspace: true, Tab: true, "Ctrl-d": true, "Ctrl-o": true, "Ctrl-k": true, "Ctrl-h": true, "Ctrl-t": true };
  expect((await results).vim).toEqual({ normal: unchanged, enterMoved: true, insertContinues: true });
}, 60_000);
