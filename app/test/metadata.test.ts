import { frontmatterBounds } from "../src/shared/frontmatter-fence";
import { blockEdit } from "../src/renderer/block-commands";
import { toggleTaskAt } from "../src/renderer/tasks";
import { expect, test } from "bun:test";
import { EditorState } from "@codemirror/state";
import { ensureSyntaxTree, foldedRanges } from "@codemirror/language";
import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { EditorView } from "@codemirror/view";
import { parseByteText } from "../src/renderer/byte-text";
import { metadataEnd, metadataField, metadataFold } from "../src/renderer/metadata";
import { canPasteLink } from "../src/renderer/paste-context";
import { referenceContext } from "../src/renderer/reference-context";
import { splitFrontmatter } from "../src/shared/document-title";
import { runFold, writingFolding } from "../src/renderer/folding";

// State and decorations only. No DOM, browser or Electron is started.
const previousWindow = Object.getOwnPropertyDescriptor(globalThis, "window");
Object.defineProperty(globalThis, "window", { value: {}, configurable: true });
const { buildLiveDecorations, frontmatterExtension } = await import("../src/renderer/live");
if (previousWindow) Object.defineProperty(globalThis, "window", previousWindow);
else Reflect.deleteProperty(globalThis, "window");
const host = { baseUrl: () => null, openLink() {}, renderFragment: async () => ({ html: "", urls: {} }) };

const yaml = (chars: number) => "title: Long\nnotes: |\n" + "  *filler* [logo]: ./meta.png # not a heading\n".repeat(Math.ceil(chars / 44));
const body = "\n# Body *here*\n\n[logo]: ./real.png\n\nSelect this text.\n";
function stateFor(source: string, withField = true) {
  const parsed = parseByteText(source);
  const state = EditorState.create({ doc: parsed.text, extensions: [markdown({ base: markdownLanguage }), writingFolding, ...(withField ? [frontmatterExtension] : [])] });
  ensureSyntaxTree(state, state.doc.length, 5000);
  return state;
}
function muted(state: EditorState): number {
  let lines = 0;
  for (const set of state.facet(EditorView.decorations)) {
    if (typeof set === "function") continue;
    for (const cursor = set.iter(); cursor.value; cursor.next()) if (cursor.value.spec.class === "cm-frontmatter") lines++;
  }
  return lines;
}
// What each surface takes the boundary to be, as an editor position.
function surfaces(state: EditorState) {
  const end = metadataEnd(state);
  const live = buildLiveDecorations(state, host);
  let firstLive = Infinity;
  for (const cursor = live.iter(); cursor.value; cursor.next()) firstLive = Math.min(firstLive, cursor.from);
  const mutedLines = muted(state);
  let fold: { from: number; to: number } | undefined;
  runFold({ state: state.update({ selection: { anchor: 5 } }).state, dispatch(tr: { effects: { value: { from: number; to: number } }[] | { value: { from: number; to: number } } }) { const effects = Array.isArray(tr.effects) ? tr.effects : [tr.effects]; fold = effects[0]?.value; }, focus() {} } as unknown as EditorView, "fold");
  const at = state.doc.toString().indexOf("this");
  const selecting = (from: number) => state.update({ selection: { anchor: from, head: from + 4 } }).state;
  return {
    end, liveStartsAfter: firstLive >= end, mutedLines, foldTo: fold?.to,
    pasteInside: canPasteLink(selecting(state.doc.toString().indexOf("Long"))), pasteBody: canPasteLink(selecting(at)),
    definitions: referenceContext(state, ensureSyntaxTree(state, state.doc.length, 5000)!),
  };
}

test("every editor surface puts the end of the metadata block in the same place, at any length", () => {
  for (const size of [200, 3_900, 4_100, 5_000, 19_000, 21_000, 60_000]) for (const close of ["---", "---  	", "--- "]) for (const [bom, eol] of [["", "\n"], ["﻿", "\r\n"]] as const) {
    const source = (bom + "---\n" + yaml(size) + "...\n# Still metadata\n" + close + "\n" + body).replace(/\n/g, eol);
    const state = stateFor(source);
    const text = state.doc.toString(), expected = text.indexOf("\n" + close + "\n") + close.length + 2;
    const seen = surfaces(state);
    expect(seen.end).toBe(expected);
    expect(text.slice(seen.end)).toBe(splitFrontmatter(text).body);
    expect(seen.liveStartsAfter).toBe(true);
    expect(seen.mutedLines).toBe(state.doc.lineAt(expected - 1).number);
    expect(seen.foldTo).toBe(expected - 1);
    expect(seen.pasteInside).toBe(false);
    expect(seen.pasteBody).toBe(true);
    // The definition inside the YAML is metadata. Only the one in the body counts.
    expect(seen.definitions).toBe("[logo]: ./real.png");
    expect(metadataFold(state)).toEqual({ from: 3, to: expected - 1 });
  }
});

test("documents without a closed block have no metadata", () => {
  for (const source of ["# Heading\n\n---\n\nText", "---\ntitle: never closed\n\n# Heading", "---\ntitle: Test\n...\n\n# Heading", "---\n---\n\nTwo rules", " ---\ntitle: x\n---\n", "", "---"]) {
    const state = stateFor(source);
    expect(metadataEnd(state)).toBe(0);
    expect(metadataFold(state)).toBeNull();
  }
  expect(metadataEnd(stateFor("---\n\n---\nBody"))).toBe(9);
  expect(metadataEnd(stateFor("---\ntitle: x\n---"))).toBe(16);
});

test("the cached boundary equals a fresh scan after every edit, and ordinary typing reads no lines", () => {
  let seed = 9;
  const rand = (max: number) => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed % max; };
  const inserts = ["x", "\n", "---\n", "\n---\n", "...", "-", "\n\n", " "];
  for (const source of ["---\n" + yaml(300) + "---\n" + body, "---\ntitle: open\n\n" + body.repeat(3), "# Plain\n\n" + body.repeat(3)]) {
    let state = stateFor(source);
    for (let step = 0; step < 500; step++) {
      const from = rand(state.doc.length + 1), to = Math.min(state.doc.length, from + (rand(4) === 0 ? rand(12) : 0));
      state = state.update({ changes: { from, to, insert: inserts[rand(inserts.length)]! } }).state;
      const fresh = stateFor(state.doc.toString(), false);
      if (metadataEnd(state) !== metadataEnd(fresh)) throw new Error(`step ${step}: ${metadataEnd(state)} != ${metadataEnd(fresh)}\n${JSON.stringify(state.doc.toString().slice(0, 200))}`);
      // The muted lines are exactly the lines of the block.
      const expected = metadataEnd(fresh) ? state.doc.lineAt(metadataEnd(fresh) - 1).number : 0;
      if (muted(state) !== expected) throw new Error(`step ${step}: ${muted(state)} muted lines, expected ${expected}\n${JSON.stringify(state.doc.toString().slice(0, 200))}`);
    }
  }
  // A block that ends the document with no line break stops being one when its last line is typed on.
  let last = stateFor("---\ntitle: x\n---");
  expect(metadataEnd(last)).toBe(16);
  last = last.update({ changes: { from: 16, insert: "x" } }).state;
  expect(metadataEnd(last)).toBe(0);
  expect(muted(last)).toBe(0);
  // Replacing a character in the block with a line break keeps the end where it was and adds a muted line.
  let split = stateFor("---\ntitle: x\n---\nBody");
  split = split.update({ changes: { from: 9, to: 10, insert: "\n" } }).state;
  expect([metadataEnd(split), muted(split)]).toEqual([17, 4]);
  // Typing in the body of a document with a 5 KB block: the boundary object is reused and no line is read.
  let state = stateFor("---\n" + yaml(5_000) + "---\n" + body.repeat(200));
  const before = state.field(metadataField);
  const tr = state.update({ changes: { from: state.doc.length - 10, insert: "typed" } });
  let lines = 0;
  const line = tr.newDoc.line.bind(tr.newDoc);
  tr.newDoc.line = n => { lines++; return line(n); };
  state = tr.state;
  expect(state.field(metadataField)).toBe(before);
  expect(lines).toBe(0);
});

test("an edited dash fence starts and ends the editor metadata fold", () => {
  let state = stateFor("---\ntitle: Test\n...\n\n# Body");
  expect(metadataFold(state)).toBeNull();
  state = state.update({ changes: { from: 16, to: 19, insert: "---\t" } }).state;
  expect(metadataFold(state)).toEqual({ from: 3, to: 20 });
  state = state.update({ changes: { from: 16, to: 20, insert: "..." } }).state;
  expect(metadataFold(state)).toBeNull();
  expect(foldedRanges(state).size).toBe(0);
});

test("a single-word footnote definition has the same Live styling as its reference", () => {
  const state = stateFor("See [^n].\n\n[^n]: word");
  const decorated: string[] = [];
  for (const cursor = buildLiveDecorations(state, host).iter(); cursor.value; cursor.next()) {
    if (cursor.value.spec.class === "cm-footnote-ref") decorated.push(state.sliceDoc(cursor.from, cursor.to));
  }
  expect(decorated).toEqual(["[^n]", "[^n]"]);
});

test("Read, Live, block commands and task ordinals agree about leading YAML", () => {
  for (const eol of ["\n", "\r\n", "\r"]) {
    for (const [header, closed] of [
      ["---\ntitle: x\n- [ ] sample\n--- \n\n", true],
      ["--- \ntitle: x\n- [ ] sample\n...\n---\n\n", true],
      ["---\ntitle: x\n- [ ] sample\n...\n\n", false],
      ["---\ntitle: x\n- [ ] sample\n\n", false],
      ["---\n---\n\n", false],
      ["---\n\n---\n", true],
    ] as const) {
      const bom = eol === "\n" ? "" : "\uFEFF";
      const text = bom + (header + "- [ ] visible").replaceAll("\n", eol);
      const bounds = frontmatterBounds(text);
      expect(!!bounds).toBe(closed);
      const state = stateFor(text);
      const read = splitFrontmatter(text.slice(bom.length));
      expect(read.body).toBe(state.doc.sliceString(metadataEnd(state)).replaceAll("\n", eol));
      const first = closed ? "visible" : header.includes("sample") ? "sample" : "visible";
      expect(toggleTaskAt(text, 0)).toBe(text.replace(`[ ] ${first}`, `[x] ${first}`));
      if (header.includes("title")) {
        const at = text.indexOf("title");
        expect(blockEdit(text, { from: at, to: at }, "heading-1").changes.length === 0).toBe(closed);
      }
    }
  }
});
