import { expect, test } from "bun:test";
import path from "node:path";
import { renderBlocks } from "../src/main/markdown";
import { runDom } from "./dom-runner";

test("a prepared launch document opens with the saved settings, a restored pin renders only when shown, and panes share one KaTeX stylesheet", async () => {
  const rendered = Object.fromEntries(await Promise.all(["one", "two", "pin"].map(async name => [name, await renderBlocks(`# ${name}\n\nText of ${name} with $x^2$.\n`, `/tmp/${name}.md`)] as const)));
  expect(await runDom(path.join(import.meta.dir, "renderer/startup.ts"), {
    rendered,
    html: await Bun.file(path.join(import.meta.dir, "../src/renderer/index.html")).text(),
    css: await Bun.file(path.join(import.meta.dir, "../src/renderer/style.css")).text(),
  })).toEqual({
    // The pane was created before the ready reply, with the mode the settings message carried.
    modeBeforeReady: "split",
    names: ["/tmp/pin.md:true", "/tmp/one.md:false", "/tmp/two.md:false"],
    mountedPins: [3],
    askedBeforeShown: 0,
    whileWaiting: "two",
    asked: [3],
    afterWake: "pin",
    returned: "pin",
    askedAfterReturn: 1,
    // Two more panes were made and removed. The document still links the KaTeX stylesheet once.
    linksWithOnePane: 1,
    linksAfterSplits: 1,
    // The editor module was asked for once, after the launch document was readable and never before.
    preload: { beforeReadable: false, afterReadable: true, once: 1 },
  });
}, 120_000);
