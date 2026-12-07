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

test("Enter leaves a two-item list and Tab nests an ordered item through the real keymap", async () => {
  expect((await results).lists).toEqual({ enter: "- a\n", tab: "1. a\r\n   2. b\r\n", shiftTab: "1. a\n2. b\n", plainTab: "  plain", tableTab: true });
}, 60_000);

test("typing a delimiter over a selection wraps it, and plain typing is left alone", async () => {
  expect((await results).wrap).toEqual({ wrapped: true, undone: true, plain: true });
}, 60_000);

test("Live shows code in link labels, opens bare URLs and jumps to footnotes without changing the source", async () => {
  expect((await results).fidelity).toEqual({ labelText: true, opened: ["https://y.test/a"], jumped: true, indentedCode: true, source: true });
}, 60_000);

test("the spelling checker reads prose and skips front matter, code and addresses in Source and Live", async () => {
  const expected = { prose: true, last: true, frontmatter: false, code: false, url: false, fence: false, source: true };
  expect((await results)["spelling-source"]).toEqual(expected);
  expect((await results)["spelling-live"]).toEqual(expected);
}, 60_000);

test("a click in a rendered code block puts the caret on the clicked line and keeps the line in place", async () => {
  expect((await results).codeClick).toEqual({ line: "const line40 = 40;", column: true, stayed: true, source: true });
}, 60_000);

test("an image stays on screen and nothing below it moves while its source is edited in Live", async () => {
  expect((await results).imageEditing).toEqual({ enter: true, alt: true, typing: true, replaced: true, leave: true, badWhileEditing: true, badAfterLeaving: true, source: true });
}, 60_000);

test("the first frame of Live shows no raw Markdown on a returning tab or after switching from Source", async () => {
  expect((await results).liveFirstFrame).toEqual({ tabReturn: { deep: true, lines: true, raw: 0, later: 0 }, modeSwitch: { deep: true, lines: true, raw: 0, later: 0 } });
}, 60_000);

test("the first block command waits for its parser and then edits the current document", async () => {
  expect((await results).lazyBlock).toEqual({ waited: true, first: "## Title line\n\nBody typed", second: "Title line\n\nBody typed", undone: true });
}, 60_000);

test("Source wrapping and line numbers are optional, and the defaults are the layout as it was", async () => {
  const plain = { wrapped: true, sideways: false, numbers: "", beside: null };
  expect((await results).sourceLayout).toEqual({
    defaults: plain,
    numbers: { wrapped: true, sideways: false, numbers: "12345", beside: true },
    unwrapped: { wrapped: false, sideways: true, numbers: "12345", beside: true },
    // Live is prose: it wraps and has no numbers whatever the settings say.
    live: plain,
    split: { wrapped: false, sideways: true, numbers: "12345", beside: true },
    restored: plain,
    source: true,
  });
}, 60_000);

test("Command-click opens the original URL pasted over a selection in Live", async () => {
  expect((await results).pastedHref).toBe("https://example.test/?q=1&copy;2");
}, 60_000);
