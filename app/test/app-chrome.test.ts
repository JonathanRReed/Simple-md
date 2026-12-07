import { expect, test } from "bun:test";
import path from "node:path";
import { renderBlocks } from "../src/main/markdown";
import { runDom } from "./dom-runner";
const result = (async () => runDom(path.join(import.meta.dir, "renderer/app-chrome.ts"), {
  rendered: await renderBlocks("# Title\n\nText\n", "/tmp/one/README.md"),
  html: await Bun.file(path.join(import.meta.dir, "../src/renderer/index.html")).text(),
  css: await Bun.file(path.join(import.meta.dir, "../src/renderer/style.css")).text(),
}))();
result.catch(() => undefined);
test("active titles, duplicate tab names, middle truncation and split file names stay visible", async () => {
  expect(await result).toMatchObject({ activeTitle: true, duplicateNames: true, middleTruncation: true, paneNames: true });
}, 60_000);
test("a typed key rewrites nothing in the window title or the tab bar", async () => {
  const { typing, queuedMicrosecondsPerKey } = await result;
  console.log(`app chrome per key: ${typing.titleWrites} title writes and ${typing.tabWrites} tab bar writes in 1000 keys, work queued behind each key ${queuedMicrosecondsPerKey} us on average`);
  expect(typing).toEqual({ mirrored: true, titleWrites: 0, tabWrites: 0, tabChanges: [], stillEdited: true });
}, 60_000);
