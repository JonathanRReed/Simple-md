import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { deepStrictEqual, ok } from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { EditorState } from "@codemirror/state";
import { BlockStreams } from "../src/main/block-stream";
import { calculateBlockChanges } from "../src/main/block-changes";
import { renderBlocks, renderWork } from "../src/main/markdown";
import { BlockAccumulator, type BlockUpdate } from "../src/shared/block-update";
import type { RenderedBlock } from "../src/shared/render-core";
import { perfFixtures } from "./perf-fixtures";
import { byteText, parseByteText } from "../src/renderer/byte-text";
import { editorText } from "../src/renderer/editor-text";
import { publishEdit } from "../src/renderer/edit-sync";
import { DocumentSession } from "../src/main/document-session";
import { makeDocumentId, makeRevisionId } from "../src/shared/types";
import { readTabBlocks } from "../src/renderer/read-tab";

const app = new URL("../", import.meta.url);
const source = (file: string) => readFileSync(new URL(file, app), "utf8");
const git = (...args: string[]) => execFileSync("git", args, { cwd: app, encoding: "utf8" }).trim();
const revision = git("rev-parse", "HEAD");
const baselinePath = new URL("./perf-scorecard-baseline.json", import.meta.url);

function appendWork() {
  const block: RenderedBlock = { key: "sample", html: "<p>Sample</p>", urls: {}, sourceRange: [0, 1] };
  let priorReferencesRead = 0;
  const retained = new BlockAccumulator(new Proxy([], {
    get(target, key, receiver) {
      if (typeof key === "string" && /^\d+$/.test(key)) priorReferencesRead++;
      return Reflect.get(target, key, receiver);
    },
  }));
  const batch: BlockUpdate = { kind: "append", blocks: Array.from({ length: 200 }, () => block) };
  for (let i = 0; i < 200; i++) retained.apply(batch);
  if (retained.blocks.length !== 40_000) throw new Error("Append probe lost blocks");
  return priorReferencesRead;
}

async function streamProbe(text: string, path: string) {
  const streams = new BlockStreams();
  const before = renderWork().documentsParsed;
  const first = await streams.start(text, path);
  const accumulated = new BlockAccumulator(first.blocks.slice());
  for (;;) {
    const update = await streams.next(first.stream!);
    if (update.kind === "done") {
      if (!update.complete) throw new Error("Probe stream was interrupted");
      break;
    }
    accumulated.apply(update);
  }
  return { first, firstBlocks: first.blocks.length, blocks: accumulated.blocks, parses: renderWork().documentsParsed - before };
}

const fixtures = perfFixtures();
const code = await streamProbe(fixtures["fences.md"]!, "/scorecard/fences.md");
const diagram = await streamProbe(fixtures["diagrams.md"]!, "/scorecard/diagrams.md");
const references = "[x]: /a\n".repeat(2200) + "\n# First visible heading\n\n" + "A paragraph. ".repeat(21_000);
const reference = await streamProbe(references, "/scorecard/reference-prefix.md");
if (!reference.blocks.some(block => block.html.includes("<h1"))) throw new Error("Probe lost the heading");

const before = "# Rewrite\n\nA red marker.\n";
const after = "# Rewrite\n\nA blue marker.\n";
const changed = await calculateBlockChanges(before, after, "/scorecard/rewrite.md");
const changedLines = changed.changed.flatMap(([start, end]) => after.split("\n").slice(start, end));
const typingText = fixtures["typing-100k.md"]!;
const parsed = parseByteText(typingText);
const editor = EditorState.create({ doc: parsed.text, extensions: [byteText.init(() => parsed.format), editorText] });
const update = editor.update({ changes: { from: editor.doc.length, insert: "x" } }).state.field(editorText);
const session = new DocumentSession(makeDocumentId(1), null, typingText);
const base = session.revisionId, editRevision = makeRevisionId(base + 1);
let editBytes = 0;
const accepted = await publishEdit(async change => {
  editBytes += typeof change === "string" ? Buffer.byteLength(change)
    : change.changes.reduce((sum, span) => sum + Buffer.byteLength(span.insert), 0);
  return typeof change === "string" ? session.edit(change, editRevision) : session.editDelta(change, editRevision);
}, update.text, base, update.changes, () => true);
ok(accepted);
deepStrictEqual(session.text, typingText + "x");
const tabFile = "/scorecard/typing-100k.md";
const tabBlocks = (await renderBlocks(typingText, tabFile)).blocks;
await renderBlocks(typingText.replace("typing", "tab-B!"), "/scorecard/tab-b.md");
const tabAnchor = { kind: "line", line: 31, offset: 0 } as const;
const oldWork = renderWork().documentsParsed;
const oldCpu = process.cpuUsage();
const oldTab = await renderBlocks(typingText, tabFile);
const oldTabCpu = process.cpuUsage(oldCpu);
const oldTabParses = renderWork().documentsParsed - oldWork;
const newWork = renderWork().documentsParsed;
const newCpu = process.cpuUsage();
const tab = readTabBlocks(tabBlocks, tabAnchor, true);
const revisited = tab.complete ? tab.blocks : (await renderBlocks(typingText, tabFile)).blocks;
const newTabCpu = process.cpuUsage(newCpu);
const tabRevisit = {
  blocks: revisited.length,
  parses: { before: oldTabParses, after: renderWork().documentsParsed - newWork },
  headlessCpuUs: { before: oldTabCpu.user + oldTabCpu.system, after: newTabCpu.user + newTabCpu.system },
};
deepStrictEqual(revisited, oldTab.blocks);
console.log("100k Read tab render work", tabRevisit);
const distinct = (matches: Iterable<RegExpMatchArray>) => new Set([...matches].map(match => match[1]!.trim().toLowerCase())).size;
const css = source("src/renderer/style.css");
const fontFiles = [...new Bun.Glob("*.{woff2,woff,ttf}").scanSync(fileURLToPath(new URL("node_modules/katex/dist/fonts/", app)))];
const shippedFonts = source("build.ts").includes('await cp("node_modules/katex/dist/fonts"') ? fontFiles : fontFiles.filter(name => name.endsWith(".woff2"));
const fontBytes = shippedFonts.reduce((bytes, name) => bytes + Bun.file(new URL("node_modules/katex/dist/fonts/" + name, app)).size, 0);
const measured = {
  editBytes,
  changedText: changedLines.join("\n"),
  styleDrift: [distinct(css.matchAll(/(#[\da-f]{3,8})\b/gi)), distinct(css.matchAll(/border-radius:([^;}]+)/g)), distinct(css.matchAll(/font-size:([^;}]+)/g))],
  priorReferencesRead: appendWork(),
  codeParses: code.parses,
  diagramParses: diagram.parses,
  referencePrefixBlocks: reference.firstBlocks,
  fontBytes,
};

if (process.argv.includes("--record-baseline")) {
  if (revision !== git("rev-parse", "main") || git("status", "--porcelain", "--untracked-files=no")) throw new Error("Record the baseline on the clean main revision.");
  writeFileSync(baselinePath, JSON.stringify({ revision, measured }, null, 2) + "\n");
}

const baseline = JSON.parse(readFileSync(baselinePath, "utf8")) as { revision: string; measured: typeof measured };
const rows = [
  ["Distinct serious problems", "Needs manual audit", "0"],
  ["Unsaved text surviving a crash", "Needs perf:gate / crash replay", "100% older than 2 s"],
  ["Document text sent per keystroke, 100k file", `${measured.editBytes} UTF-8 bytes on smd:edit`, "95% less"],
  ["Changed text marked after an outside rewrite", JSON.stringify(measured.changedText) + " marked in one rewrite", "95% of changed spans"],
  ["Open after last window closed, p95", "Needs perf:gate", "≤ 70 ms"],
  ["First screen of a 20 MB file, p95", "Needs perf:gate", "≤ 62 ms"],
  ["Themes passing chrome text contrast", "Needs rendered contrast check", "8 of 8"],
  ["Style drift in style.css", measured.styleDrift.join(", "), "14, 4, 7"],
  ["Steps from download to double-click opens SimpleMD", "Needs install walkthrough", "3"],
  ["Speed-gate noise", "Needs repeated perf:gate runs", "≤ 3%"],
];
console.log(`Headless scorecard for ${revision}; baseline ${baseline.revision}`);
for (const [name, value, target] of rows) console.log(`${name} | ${value} | ${target}`);
console.table(Object.entries(measured).map(([probe, value]) => ({ probe, main: JSON.stringify(baseline.measured[probe as keyof typeof measured]), current: JSON.stringify(value) })));
deepStrictEqual(code.blocks, (await renderBlocks(fixtures["fences.md"]!, "/scorecard/fences.md")).blocks);

if (process.argv.includes("--check")) {
  ok(editBytes <= Buffer.byteLength(update.text) * 0.05);
  deepStrictEqual(tabRevisit.parses, { before: 1, after: 0 });
  deepStrictEqual([measured.priorReferencesRead, measured.codeParses, measured.diagramParses], [0, 1, 1]);
  ok(reference.first.blocks.some(block => block.html.includes("First visible heading")));

  const padding = "A complete paragraph.\n\n".repeat(12_000);
  const cases = [
    { name: "frontmatter.md", text: `---\ndescription: ${"x".repeat(10_000)}\n---\n# After frontmatter\n\n${padding}`, first: "After frontmatter" },
    { name: "fence.md", text: `~~~ts\n${"const value = 1;\n".repeat(700)}// End of the first fence\n~~~\n\n${padding}`, first: "End of the first fence" },
    { name: "table.md", text: `| a | b |\n| - | - |\n${"| a | b |\n".repeat(900)}| last cell | b |\n\n${padding}`, first: "last cell" },
    { name: "late-reference.md", text: `# [A link][ref]\n\n${padding}\n[ref]: https://example.test/\n`, first: 'href="https://example.test/"' },
    { name: "large.mdx", text: `# A component\n\n<Box>\n\n~~~ts\nconst example = 1;\n~~~\n\n</Box>\n\n${padding}`, first: "A component" },
    { name: "math.md", text: "# Math\n\n~~~math\nx^2\n~~~", first: 'class="katex' },
    { name: "empty.md", text: "", first: undefined },
  ];
  for (const { name, text, first } of cases) {
    const path = `/scorecard/${name}`;
    const stream = await streamProbe(text, path);
    const initial = stream.first.blocks.map(block => block.html).join("");
    const final = (await renderBlocks(text, path)).blocks;
    ok(first === undefined ? initial === "" : initial.includes(first), `Wrong initial render for ${name}`);
    // MDX uses the plain parent's key when applying a child highlight.
    deepStrictEqual(stream.blocks.map(({ key: _key, ...block }) => block), final.map(({ key: _key, ...block }) => block), name);
  }
}
