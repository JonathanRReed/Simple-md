import { expect, test } from "bun:test";
import path from "node:path";
import { renderBlocks } from "../src/main/markdown";
import { runDom } from "./dom-runner";

test("Read history, Find and code copy survive interaction with a mounted document", async () => {
  const text = "# Start\n\n[Missing](#not-a-heading) [Destination](#destination)\n\nneedle first\n\n"
    + "A paragraph about reading. ".repeat(180)
    + "\n\n# Destination\n\nneedle second\n\n```js\nconst value = 42;\n\n```\n\n"
    + "A paragraph about reading. ".repeat(180);
  const result = await runDom(path.join(import.meta.dir, "renderer/read-interaction.ts"), {
    text, rendered: await renderBlocks(text, "/read-interaction.md"),
    html: await Bun.file(path.join(import.meta.dir, "../src/renderer/index.html")).text(),
    css: await Bun.file(path.join(import.meta.dir, "../src/renderer/style.css")).text(),
  });
  expect(result).toEqual({ missing: true, forward: true, match: "3 of 3", scrollChanges: 0, focus: true, copied: true, denied: true,
    closedNext: true, closedPrevious: true, softBreak: true, hardBoundaries: true, horizontal: true });
}, 60_000);
