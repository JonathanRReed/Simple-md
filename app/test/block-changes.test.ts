import { expect, test } from "bun:test";
import { differingLines } from "../src/shared/anchor-matches";
import { calculateBlockChanges, diffSourceBlocks } from "../src/main/block-changes";

test("insertion leaves following blocks unchanged", async () => {
  expect(await calculateBlockChanges("# Title\n\nOne\n\nTwo", "# Title\n\nNew\n\nOne\n\nTwo", null))
    .toMatchObject({ changed: [[2, 3]], deleted: [] });
});
test("deletion marks the following boundary and the end of an empty document", async () => {
  expect(await calculateBlockChanges("# Title\n\nOne\n\nTwo", "# Title\n\nTwo", null))
    .toEqual({ changed: [], deleted: [2], removed: [{ line: 2, text: "One", block: true }] });
  expect(await calculateBlockChanges("Stay\n\nGone", "Stay", null)).toEqual({ changed: [], deleted: [1], removed: [{ line: 1, text: "Gone", block: true }] });
  expect(await calculateBlockChanges("Gone", "", null)).toEqual({ changed: [], deleted: [0], removed: [{ line: 0, text: "Gone", block: true }] });
});
test("moved blocks get an insertion and a deletion without marking retained blocks", async () => {
  expect(await calculateBlockChanges("A\n\nB\n\nC", "B\n\nC\n\nA", null))
    .toEqual({ changed: [[4, 5]], deleted: [0], removed: [{ line: 0, text: "A", block: true }] });
});
test("an edit inside a long multiline paragraph marks only that paragraph", async () => {
  const paragraph = Array.from({ length: 1000 }, (_, i) => `Line ${i} with text.`).join("\n");
  const before = `# Unchanged\n\n${paragraph}\n\nLast.`;
  expect(await calculateBlockChanges(before, before.replace("Line 500", "Edited 500"), null))
    .toMatchObject({ changed: [[2, 1002]], deleted: [] });
});
test("frontmatter and MDX reuse parser source ranges", async () => {
  const before = '---\ntitle: Before\n---\n\n# Same\n\n<Component>\n\nInside\n\n</Component>\n\nEnd';
  expect((await calculateBlockChanges(before, before.replace("Before", "After"), "/tmp/doc.mdx")).changed).toEqual([[0, 3]]);
  const changes = await calculateBlockChanges(before, before.replace("Inside", "Edited"), "/tmp/doc.mdx");
  expect(changes.changed.length).toBeGreaterThan(0);
  expect(changes.changed.every(([start, end]) => start >= 6 && end <= 11)).toBe(true);
});
test("CRLF and BOM preserve equivalent content fingerprints", async () => {
  expect(await calculateBlockChanges("\uFEFF# Same\r\n\r\nParagraph\r\n", "# Same\n\nParagraph\n", null)).toEqual({ changed: [], deleted: [] });
  expect(await calculateBlockChanges("# Same\r\n\r\nOld\r\n", "# Same\r\n\r\nNew\r\n", null)).toMatchObject({ changed: [[2, 3]], deleted: [] });
});
test("duplicate block occurrences keep ordered identities", async () => {
  expect(await calculateBlockChanges("Same\n\nSame\n\nLast", "Same\n\nNew\n\nSame\n\nLast", null)).toMatchObject({ changed: [[2, 3]], deleted: [] });
});
test("many small blocks do not require a quadratic diff table", () => {
  const before = Array.from({ length: 10000 }, (_, i) => `Block ${i}`).join("\n");
  const blocks = Array.from({ length: 10000 }, (_, i) => ({ sourceRange: [i, i + 1] satisfies [number, number] }));
  expect(diffSourceBlocks(before, blocks, before.replace("Block 5000\n", "Edited 5000\n"), blocks)).toMatchObject({ changed: [[5000, 5001]], deleted: [] });
});

test("changed reference definitions mark the block whose rendered link changed", async () => {
  const before = "# Same\n\nA [reference][target].\n\nUnchanged.\n\n[target]: https://before.example\n";
  expect(await calculateBlockChanges(before, before.replace("before.example", "after.example"), null))
    .toMatchObject({ changed: [[2, 3]], deleted: [] });
});

test("large documents skip change rendering with a quiet status note", async () => {
  const { calculateBlockChanges } = await import("../src/main/block-changes");
  expect(await calculateBlockChanges("Small", "x".repeat(2 * 1024 * 1024 + 1), null)).toEqual({ changed: [], deleted: [], note: "Change highlights are off above 2 MB." });
});


test("lists report individual changed lines, including nested items", async () => {
  const before = "# Plan\n\n- One\n- Two\n  - Nested\n- Three\n";
  expect(await calculateBlockChanges(before, before.replace("Two", "Revised"), null)).toMatchObject({ changed: [[3, 4]], deleted: [] });
  expect(await calculateBlockChanges(before, before.replace("Nested", "Changed nested"), null)).toMatchObject({ changed: [[4, 5]], deleted: [] });
  expect(await calculateBlockChanges(before, before.replace("- Two\n", "- New\n- Two\n"), null)).toMatchObject({ changed: [[3, 4]], deleted: [] });
});


test("reference changes still mark a list whose source text stayed unchanged", async () => {
  const source = "- [Link][target]\n\n[target]: https://before.example\n";
  expect((await calculateBlockChanges(source, source.replace("before", "after"), null)).changed).toEqual([[0, 1]]);
});

test("the current text is not parsed again when it was just rendered", async () => {
  const { calculateBlockChanges } = await import("../src/main/block-changes");
  const { renderBlocks, renderWork, releaseDocument } = await import("../src/main/markdown");
  const file = "/tmp/changes-shared/note.md";
  const baseline = "# Shared core\n\nFirst paragraph.\n\n```ts\nconst a = 1\n```\n";
  const parsed = async (run: () => Promise<unknown>) => { const before = renderWork().documentsParsed; await run(); return renderWork().documentsParsed - before; };
  let text = baseline.replace("First", "Edited");
  expect(await parsed(() => renderBlocks(text, file))).toBe(1);
  // The baseline is parsed once, and the current text once more because the baseline came between.
  expect(await parsed(async () => expect(await calculateBlockChanges(baseline, text, file, "shared:1")).toMatchObject({ changed: [[2, 3]], deleted: [] }))).toBe(2);
  expect(await parsed(() => calculateBlockChanges(baseline, text, file, "shared:1"))).toBe(0);
  // Typing: each preview render is the only parse. The change calculation that follows reuses it.
  for (const word of ["Again", "Twice"]) {
    text = baseline.replace("First", word) + "\nAdded.\n";
    expect(await parsed(() => renderBlocks(text, file))).toBe(1);
    expect(await parsed(async () => expect(await calculateBlockChanges(baseline, text, file, "shared:1")).toMatchObject({ changed: [[2, 3], [8, 9]], deleted: [] }))).toBe(0);
  }
  releaseDocument(file);
});

test("the conflict comparison marks only the lines the other side lacks", () => {
  const before = ["# T", "", "same", "", "old", "", "end"];
  const after = ["# T", "", "same", "", "new", "", "extra", "", "end"];
  expect(differingLines(before, after)).toEqual({ before: new Set([4]), after: new Set([4, 6, 7]) });
  expect(differingLines(before, before)).toEqual({ before: new Set(), after: new Set() });
});

test("an agent rewrite marks replacement words and a deletion inside a retained paragraph", async () => {
  const before = "# Launch plan\r\n\r\nKeep the nightly build in staging. Remove this old step. Ship on Friday.\r\n";
  const after = "# Launch plan\r\n\r\nKeep the weekly build in staging. Ship on Monday.\r\n";
  const { words } = await calculateBlockChanges(before, after, null);
  expect(words).toEqual([{ range: [2, 3], edits: [
    { from: 9, to: 15, removed: "nightly" },
    { from: 34, to: 34, removed: "Remove this old step. " },
    { from: 42, to: 48, removed: "Friday" },
  ] }]);
});

test("a deleted sentence includes its own final punctuation", async () => {
  const before = "Keep the **nightly** build. Remove this step. Ship on Friday.\r\n";
  const after = "Keep the **weekly** build. Ship on Monday.\r\n";
  const { words } = await calculateBlockChanges(before, after, null);
  const from = after.indexOf("Ship");
  expect(words?.[0]?.edits).toContainEqual({ from, to: from, removed: "Remove this step. " });
});

test("a paragraph inserted before a rewrite does not spend the word budget on the same pair twice", () => {
  const original = Array.from({ length: 16 }, (_, i) => `${i} ${"x".repeat(8500)} nightly build`);
  const before = original.flatMap((line, i) => [line, `Anchor ${i}`]);
  const after = original.flatMap((line, i) => [`Inserted paragraph ${i}`, line.replace("nightly", "weekly"), `Anchor ${i}`]);
  const blocks = (lines: string[]) => lines.map((_, i) => ({ sourceRange: [i, i + 1] as [number, number] }));
  const { words } = diffSourceBlocks(before.join("\n"), blocks(before), after.join("\n"), blocks(after));
  expect(words?.map(({ range }) => range[0])).toEqual(original.map((_, i) => i * 3 + 1));
});

test("small audit-style rewrites mark their exact source words across a document", async () => {
  const replacements = [
    ["Warm startup takes about OLD milliseconds after first launch.", "seventy", "eighty"],
    ["# OLD reading defaults by platform", "Current", "Proposed"],
    ["- Keep the OLD release channel available through Friday.", "stable", "preview"],
    ["  - The OLD build also carries the separate command line tool.", "signed", "unsigned"],
    ["The reviewer confirmed **OLD** behavior in a disposable profile.", "offline", "online"],
    ["See the [OLD guide](./docs/cli.md) for the installation steps.", "developer", "operator"],
    ["The fallback reads \x60OLD.json\x60 before it checks the other files.", "state", "index"],
    ["1. Run the OLD workflow against the pinned commit.", "desktop", "release"],
    ["A cancelled save leaves the OLD draft open for further edits.", "original", "edited"],
    ["The protocol copies a maximum of OLD bytes in one message.", "1024", "2048"],
    ["> Check that the OLD build opens an alias from Finder.", "packaged", "installed"],
    ["The package preserves the current OLD across a safe save.", "permissions", "attributes"],
    ["The default path stays under OLD on a fresh install.", "Downloads", "Documents"],
    ["The team shipped the OLD preview alongside the desktop app.", "Linux", "Windows"],
    ["A long table can scroll OLD within the reading column.", "horizontally", "vertically"],
    ["Load the OLD description from the local file.", "English", "français"],
    ["If the request fails, leave the OLD note in place.", "active", "previous"],
    ["Write the report to the OLD folder when export succeeds.", "source", "output"],
    ["The process only accepts OLD connections on this socket.", "local", "authenticated"],
    ["Save a copy and open the OLD document after confirmation.", "pending", "archived"],
    ["Only the OLD toolbar moves when the window is resized.", "top", "bottom"],
    ["The reviewer measured OLD samples with the app in the tray.", "twenty", "forty"],
    ["Check the document starts at the OLD heading after returning.", "selected", "requested"],
    ["When the worker stalls, display the OLD revision in Read.", "latest", "cached"],
    ["Keep the checkboxes OLD when the stream is live.", "disabled", "visible"],
    ["The command exits when the OLD closes during the stream.", "tab", "window"],
    ["The save dialog suggests the OLD folder if there was one.", "parent", "current"],
    ["The live renderer retains OLD blocks across each incoming update.", "unchanged", "finished"],
    ["- [ ] Compare the OLD build with the previous desktop release.", "arm64", "universal"],
    ["Open the OLD file with a single explicit command.", "Markdown", "MDX"],
  ] as const;
  const before = replacements.map(([line, old]) => line.replace("OLD", old)).join("\n\n");
  const after = replacements.map(([line, , next]) => line.replace("OLD", next)).join("\n\n");
  const { words } = await calculateBlockChanges(before, after, null);
  const lines = after.split("\n");
  expect(words?.flatMap(({ range, edits }) => edits.map(edit => [range[0], lines[range[0]]!.slice(edit.from, edit.to), edit.removed])))
    .toEqual(replacements.map(([, before, after], index) => [index * 2, after, before]));
});

test("a long dissimilar rewrite keeps the block mark and bounds the previous-text excerpt", async () => {
  const before = ("old ").repeat(6_000), after = ("new ").repeat(6_000);
  const result = await calculateBlockChanges(before, after, null);
  expect(result.changed).toEqual([[0, 1]]);
  expect(result.words).toBeUndefined();
  expect(result.removed?.[0]?.text).toBe(before.slice(0, 4096) + "…");
});

test("widely spaced edits in a long paragraph still mark only the changed words", async () => {
  const retained = Array.from({ length: 350 }, (_, index) => "entry" + index).join(" ");
  const before = "# Operations\n\nRun the nightly check. " + retained + " Then publish the draft report.";
  const after = before.replace("nightly", "weekly").replace("draft", "final");
  const result = await calculateBlockChanges(before, after, null);
  const paragraph = after.split("\n")[2]!;
  expect(result.words?.flatMap(({ edits }) => edits.map(edit => [paragraph.slice(edit.from, edit.to), edit.removed])))
    .toEqual([["weekly", "nightly"], ["final", "draft"]]);
});

test("short headings and bullets keep word-level diffs for genuine 1-word edits", async () => {
  const heading = await calculateBlockChanges("## Old Title\n", "## Old Documentation\n", null);
  expect(heading.words).toEqual([{ range: [0, 1], edits: [{ from: 7, to: 20, removed: "Title" }] }]);
  const bullet = await calculateBlockChanges("- Fix bug\n", "- Fix authentication\n", null);
  expect(bullet.words).toEqual([{ range: [0, 1], edits: [{ from: 6, to: 20, removed: "bug" }] }]);
  // Completely unrelated short replacements still stay block-level.
  const unrelated = await calculateBlockChanges("# Old\n", "# New\n", null);
  expect(unrelated.words).toBeUndefined();
});

test("CJK text diffs cleanly at character granularity", async () => {
  const result = await calculateBlockChanges("这是旧的文档\n", "这是新的文档\n", null);
  expect(result.words).toEqual([{ range: [0, 1], edits: [{ from: 2, to: 3, removed: "旧" }] }]);
});

test("multi-paragraph insertions before a rewrite do not attach bogus previous text to inserted paragraphs", async () => {
  const before = "# Top\n\nKeep the nightly build in staging and ship on Friday.\n\n# End\n";
  const after = "# Top\n\nBrand new intro paragraph.\n\nSecond inserted paragraph.\n\nKeep the weekly build in staging and ship on Monday.\n\n# End\n";
  const result = await calculateBlockChanges(before, after, null);
  expect(result.deleted).toEqual([]);
  expect(result.removed).toBeUndefined();
  expect(result.words?.map(({ range }) => range)).toEqual([[6, 7]]);
  expect(result.words?.[0]?.edits).toEqual([
    { from: 9, to: 15, removed: "nightly" },
    { from: 45, to: 51, removed: "Friday" },
  ]);
});

test("repeated separators do not fracture Patience anchor alignment", async () => {
  const before = "# Doc\n\n---\n\nSection one.\n\n---\n\nSection two.\n\n---\n";
  const after = "# Doc\n\n---\n\nInserted note.\n\n---\n\nSection one.\n\n---\n\nSection two.\n\n---\n";
  const result = await calculateBlockChanges(before, after, null);
  expect(result.deleted).toEqual([]);
  expect(result.changed).toEqual([[4, 5], [6, 7]]);
});
