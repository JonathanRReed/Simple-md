import { expect, test } from "bun:test";
import path from "node:path";
import { renderBlocks } from "../src/main/markdown";
import { runDom } from "./dom-runner";

test("a clean hidden tab whose file changed closes and quits freely, and an edited one stays protected", async () => {
  const text = "# Original\n\nold line\n", incoming = "# Incoming\n\nnew line\n";
  expect(await runDom(path.join(import.meta.dir, "renderer/background-change.ts"), {
    text, incoming,
    rendered: await renderBlocks(text, "/tmp/one.md"),
    updated: await renderBlocks(incoming, "/tmp/one.md"),
    html: await Bun.file(path.join(import.meta.dir, "../src/renderer/index.html")).text(),
    css: await Bun.file(path.join(import.meta.dir, "../src/renderer/style.css")).text(),
  })).toEqual({ cleanCloses: true, dirtyProtected: true, takesNewText: true });
}, 120_000);
