import { expect, test } from "bun:test";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { renderBlocks } from "../src/main/markdown";
import { runDom } from "./dom-runner";

test("Read history, Find and code copy survive interaction with a mounted document", async () => {
  const columns = Array.from({ length: 12 }, (_, i) => `HeadingColumn${i + 1}`);
  const wide = [columns, columns.map(() => "---"), columns.map(name => `Value${name}`)].map(row => `| ${row.join(" | ")} |`).join("\n");
  const table = wide + "\n\n| A | B |\n| --- | --- |\n| 1 | 2 |\n";
  const text = "# Start\n\nA note[^one].\n\n[^one]: The footnote has **plain preview text**.\n\n[Missing](#not-a-heading) [Destination](#destination)\n\nneedle first\n\nBefore **prefix *chosen and extra* suffix** after.\n\n"
    + "A paragraph about reading. ".repeat(180)
    + "\n\n# Destination\n\nneedle second\n\n```js\nconst value = 42;\n\n```\n\n"
    + "A paragraph about reading. ".repeat(180) + "\n\n" + table
    + '\n<table><thead><tr><th colspan="3">Headers</th></tr></thead><tbody><tr><td rowspan="0">A</td><td colspan="2">B</td></tr><tr><td>C</td><td rowspan="2">D</td></tr><tr><td>E</td></tr></tbody><tbody><tr><td>F</td><td>G</td><td>H</td></tr></tbody></table>\n'
    + '\n[Local note](next.md) [Remote note](https://example.test/remote) [Heading](#destination) ![Local alt](local.png)\n\n'
    + '<picture><source srcset="local.png 1x, https://example.test/remote.png 2x"><img src="local.png" alt="Picture alt"></picture>\n\n'
    + '[Jump to math](#café-x2)\n\n<details><summary>Closed disclosure</summary>\n\n## Café $x^2$\n\n[After heading](#start)\n\n</details>\n\n## Répété\n\nFirst\n\n## Répété\n\nSecond\n\n![Absent](missing.png) ![Remote](https://example.test/blocked.png) ![Outside](../outside.png) ![Light only](https://example.test/light.png#gh-light-mode-only) ![Dark only](https://example.test/dark.png#gh-dark-mode-only)\n\nBad math $\\frac{$.\n\n```mermaid\ninvalid diagram content\n```\n';
  const file = path.resolve(path.sep, "simplemd-fixture", "read-interaction.md");
  const baseUrl = new URL(".", pathToFileURL(file)).href;
  const result = await runDom(path.join(import.meta.dir, "renderer/read-interaction.ts"), {
    text, table, file, baseUrl, rendered: await renderBlocks(text, file),
    html: await Bun.file(path.join(import.meta.dir, "../src/renderer/index.html")).text(),
    css: await Bun.file(path.join(import.meta.dir, "../src/renderer/style.css")).text(),
  });
  expect(result).toEqual({ footnotePreview: true, missing: true, forward: true, match: "3 of 3", scrollChanges: 0, focus: true, copied: true, denied: true,
    closedNext: true, closedPrevious: true, rememberedMatch: true, retainedTabFocus: true, softBreak: true, hardBoundaries: true, horizontal: true, tableOverflow: [0, 0, 0, 0, 0, 0], tableRegion: true, tableKeyboard: true, tableTSV: true, spannedTSV: "Headers\t\t\nA\tB\t\n\tC\tD\n\tE\t\nF\tG\tH", liveTable: true, codeLayout: true, exactRichSelection: true, clipboardHTML: true, clipboardFormatted: true, disclosed: true, keyboardAnchor: true, mathAnchor: true, headingCopy: true, outlineCopy: true, outlineTextEntry: true, imagePlaceholders: true, themedNotices: true, mathFailure: true, diagramFailure: true, relativeDestination: true, remoteDestination: true, restoredDestination: true, splitDestination: true, liveDestination: true });
}, 60_000);
