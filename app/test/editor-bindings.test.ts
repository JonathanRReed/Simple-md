import { headingLabel } from "../src/renderer/editor-headings";
import { Strikethrough } from "@lezer/markdown";
import { expect, test } from "bun:test";
import { EditorSelection, EditorState, type Transaction } from "@codemirror/state";
import { history, toggleComment, undo } from "@codemirror/commands";
import { ensureSyntaxTree } from "@codemirror/language";
import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { byteText, exactText, parseByteText } from "../src/renderer/byte-text";
import { editorText } from "../src/renderer/editor-text";
import { continueMarkup, indentListItem, mdxCommentTokens, outdentListItem, wrapSelection } from "../src/renderer/editor-bindings";
import { mdxSyntax } from "../src/renderer/mdx-syntax";
import { findMdxRanges } from "../src/shared/mdx-ranges";
import { micromark } from "micromark";
import { mdxjs } from "micromark-extension-mdxjs";

type Command = (target: { state: EditorState; dispatch(tr: Transaction): void }) => boolean;
function editor(source: string, anchor: number, head = anchor) {
  const parsed = parseByteText(source);
  let state = EditorState.create({ doc: parsed.text, selection: { anchor, head }, extensions: [history(), byteText.init(() => parsed.format), editorText, markdown({ base: markdownLanguage })] });
  ensureSyntaxTree(state, state.doc.length, 5000);
  const target = { get state() { return state; }, dispatch(tr: Transaction) { state = tr.state; ensureSyntaxTree(state, state.doc.length, 5000); } };
  return { run: (command: Command) => command(target), text: () => exactText(state), undo: () => undo(target), state: () => state };
}
function lists(state: EditorState): string {
  const out: string[] = [];
  ensureSyntaxTree(state, state.doc.length, 5000)!.iterate({ enter(node) { if (/List$|ListItem/.test(node.name)) out.push(`${node.name}@${node.from}`); } });
  return out.join(" ");
}

test("Enter on an empty item leaves the list, including the second item of a two-item list", () => {
  for (const [source, expected] of [["- a\n- ", "- a\n"], ["1. a\n2. ", "1. a\n"], ["- [ ] a\n- [ ] ", "- [ ] a\n"], ["- a\n- b\n- ", "- a\n- b\n"], ["- a\r\n- ", "- a\r\n"]] as const) {
    const e = editor(source, parseByteText(source).text.length);
    expect(e.run(continueMarkup)).toBe(true);
    expect(e.text()).toBe(expected);
    expect(e.undo()).toBe(true); expect(e.text()).toBe(source);
  }
});
test("Enter still continues lists, tasks and quotes", () => {
  for (const [source, expected] of [["- a", "- a\n- "], ["- [x] a", "- [x] a\n- [ ] "], ["> a", "> a\n> "], ["3. a", "3. a\n4. "]] as const) {
    const e = editor(source, source.length);
    expect(e.run(continueMarkup)).toBe(true);
    expect(e.text()).toBe(expected);
  }
});

test("Tab nests an ordered item by the width its parent needs", () => {
  for (const [source, at, expected] of [
    ["1. a\n2. b", 8, "1. a\n   2. b"],
    ["10. a\n11. b", 11, "10. a\n    11. b"],
    ["1.  a\n2.  b", 9, "1.  a\n    2.  b"],
    ["- a\n- b", 6, "- a\n  - b"],
    ["- [ ] a\n- [ ] b", 12, "- [ ] a\n  - [ ] b"],
    ["> 1. a\n> 2. b", 11, "> 1. a\n>    2. b"],
  ] as const) {
    const e = editor(source, at);
    expect(e.run(indentListItem)).toBe(true);
    expect(e.text()).toBe(expected);
    // The moved item is a child of the first item, not its sibling.
    expect(lists(e.state()).match(/ListItem/g)).toHaveLength(2);
    expect(lists(e.state()).match(/(?:Ordered|Bullet)List@/g)).toHaveLength(2);
    expect(e.run(outdentListItem)).toBe(true);
    expect(e.text()).toBe(source);
  }
});
test("Tab moves an item with its continuation lines and children, and touches no other line", () => {
  const source = "﻿0. zero\r\n1. one\r\n2. two\n   more\r\n   - child\r3. three\n\nAfter\r\n";
  const e = editor(source, parseByteText(source).text.indexOf("two"));
  expect(e.run(indentListItem)).toBe(true);
  expect(e.text()).toBe("﻿0. zero\r\n1. one\r\n   2. two\n      more\r\n      - child\r3. three\n\nAfter\r\n");
  expect(e.undo()).toBe(true); expect(e.text()).toBe(source);
  expect(e.run(indentListItem)).toBe(true);
  expect(e.run(outdentListItem)).toBe(true);
  expect(e.text()).toBe(source);
});
test("Tab on several selected items moves them together", () => {
  const source = "1. a\n2. b\n3. c\n4. d";
  const e = editor(source, source.indexOf("b"), source.indexOf("c"));
  expect(e.run(indentListItem)).toBe(true);
  expect(e.text()).toBe("1. a\n   2. b\n   3. c\n4. d");
});
test("Tab excludes the item at the selection's last column zero", () => {
  const source = "1. a\r\n2. b\n   continued\r\n3. c";
  const normalized = parseByteText(source).text;
  const e = editor(source, normalized.indexOf("2."), normalized.indexOf("3."));
  expect(e.run(indentListItem)).toBe(true);
  expect(e.text()).toBe("1. a\r\n   2. b\n      continued\r\n3. c");
  expect(e.undo()).toBe(true);
  expect(e.text()).toBe(source);
});
test("list Tab consumes safely on first list items and declines outside list items", () => {
  for (const [source, at] of [["1. a\n2. b", 2], ["1. a\n   2. b", 9]] as const) {
    const e = editor(source, at);
    expect(e.run(indentListItem)).toBe(true);
    expect(e.text()).toBe(source);
  }
  for (const [source, at] of [["plain text", 3], ["1. a\n   continued", 10]] as const) {
    const e = editor(source, at);
    expect(e.run(indentListItem)).toBe(false);
    expect(e.text()).toBe(source);
  }
  for (const [source, at] of [["1. a\n2. b", 8], ["plain text", 3]] as const) {
    const e = editor(source, at);
    expect(e.run(outdentListItem)).toBe(false);
    expect(e.text()).toBe(source);
  }
  const readOnly = EditorState.create({ doc: "1. a\n2. b", selection: { anchor: 8 }, extensions: [markdown({ base: markdownLanguage }), EditorState.readOnly.of(true)] });
  ensureSyntaxTree(readOnly, 9, 5000);
  expect(indentListItem({ state: readOnly, dispatch() { throw new Error("A read-only buffer changed"); } })).toBe(false);
});

test("typing a Markdown delimiter over a selection wraps it in one undo step and touches nothing else", () => {
  const source = "\uFEFFIntro\r\n\r\nBefore word and\nmore after.\r\nEnd\r";
  for (const char of ["`", "*", "_", "~", "$"]) {
    const from = parseByteText(source).text.indexOf("word"), to = parseByteText(source).text.indexOf(" after");
    const e = editor(source, from, to);
    const spec = wrapSelection(e.state(), char)!;
    e.run(target => { target.dispatch(target.state.update(spec)); return true; });
    expect(e.text()).toBe(`\uFEFFIntro\r\n\r\nBefore ${char}word and\nmore${char} after.\r\nEnd\r`);
    // The selection stays on the text, so a second asterisk makes it bold.
    expect(e.state().sliceDoc(e.state().selection.main.from, e.state().selection.main.to)).toBe("word and\nmore");
    expect(e.undo()).toBe(true); expect(e.text()).toBe(source);
  }
  const twice = editor("a word b", 2, 6);
  for (let i = 0; i < 2; i++) { const spec = wrapSelection(twice.state(), "*")!; twice.run(target => { target.dispatch(target.state.update(spec)); return true; }); }
  expect(twice.text()).toBe("a **word** b");
  const brackets = editor("a word b", 2, 6);
  brackets.run(target => { target.dispatch(target.state.update(wrapSelection(target.state, "[")!)); return true; });
  expect(brackets.text()).toBe("a [word] b");
  const parens = editor("a word b", 2, 6);
  parens.run(target => { target.dispatch(target.state.update(wrapSelection(target.state, "(")!)); return true; });
  expect(parens.text()).toBe("a (word) b");
});
test("the wrap declines with no selection, for other characters, and in code, metadata and JSX", () => {
  expect(wrapSelection(editor("a word b", 3).state(), "*")).toBeNull();
  for (const char of ["a", "{", "**", "#", "\n"]) expect(wrapSelection(editor("a word b", 2, 6).state(), char)).toBeNull();
  for (const [text, word] of [["```\nlet word = 1\n```", "word"], ["Use `word` here", "word"], ["---\ntitle: word\n---\n\nBody", "word"], ["    word in code\n", "word"], ["<div title=\"word\">\n\n</div>", "word"], ["[label](https://word.test)", "word"]] as const) {
    const at = text.indexOf(word);
    expect(wrapSelection(editor(text, at, at + word.length).state(), "*")).toBeNull();
  }
  const mdx = '<Card title="word" />\n\nValue {word}';
  for (const at of [mdx.indexOf("word"), mdx.lastIndexOf("word")]) {
    const state = EditorState.create({ doc: mdx, selection: { anchor: at, head: at + 4 }, extensions: [markdown({ base: markdownLanguage }), mdxSyntax(findMdxRanges(mdx))] });
    ensureSyntaxTree(state, state.doc.length, 5000);
    expect(wrapSelection(state, "*")).toBeNull();
  }
  const readOnly = EditorState.create({ doc: "a word b", selection: { anchor: 2, head: 6 }, extensions: [markdown({ base: markdownLanguage }), EditorState.readOnly.of(true)] });
  expect(wrapSelection(readOnly, "*")).toBeNull();
});
test("with several cursors, each selection is wrapped and each empty cursor types the character", () => {
  let state = EditorState.create({ doc: "one two three", selection: EditorSelection.create([EditorSelection.range(0, 3), EditorSelection.cursor(7), EditorSelection.range(8, 13)]), extensions: [markdown({ base: markdownLanguage }), EditorState.allowMultipleSelections.of(true)] });
  ensureSyntaxTree(state, state.doc.length, 5000);
  state = state.update(wrapSelection(state, "_")!).state;
  expect(state.doc.toString()).toBe("_one_ two_ _three_");
});

test("the comment command writes valid MDX in an MDX document and HTML comments elsewhere", () => {
  const toggled = (text: string, anchor: number, head: number, mdx: boolean) => {
    let state = EditorState.create({ doc: text, selection: { anchor, head }, extensions: [history(), markdown({ base: markdownLanguage, codeLanguages: [] }), mdxCommentTokens(() => mdx)] });
    ensureSyntaxTree(state, state.doc.length, 5000);
    const target = { get state() { return state; }, dispatch(tr: Transaction) { state = tr.state; ensureSyntaxTree(state, state.doc.length, 5000); } };
    const run = () => { expect(toggleComment(target)).toBe(true); return state.doc.toString(); };
    return { run, undo: () => { undo(target); return state.doc.toString(); } };
  };
  const text = "# Title\n\nA paragraph.\n\n<Card />\n\nLast line.\n", at = text.indexOf("A paragraph");
  // The stock MDX parser, as a site build runs it. SimpleMD's own range finder also accepts HTML comments on purpose.
  const strict = (source: string) => { try { micromark(source, { extensions: [mdxjs()] }); return null; } catch (error) { return String(error); } };
  // The HTML comment the command used to write is a syntax error in MDX.
  const html = text.replace("A paragraph.", "<!-- A paragraph. -->");
  expect(toggled(text, at, at, false).run()).toBe(html);
  expect(strict(text)).toBeNull();
  expect(strict(html)).toContain("Unexpected character `!`");
  for (const [anchor, head, expected] of [
    [at, at, text.replace("A paragraph.", "{/* A paragraph. */}")],
    [0, text.indexOf("\n\n<Card"), "{/* # Title\n\nA paragraph. */}" + text.slice(text.indexOf("\n\n<Card"))],
    [text.indexOf("Last"), text.indexOf("Last"), text.replace("Last line.", "{/* Last line. */}")],
  ] as const) {
    const e = toggled(text, anchor, head, true);
    const commented = e.run();
    expect(commented).toBe(expected);
    expect(strict(commented)).toBeNull();
    expect(findMdxRanges(commented).error).toBeUndefined();
    expect(findMdxRanges(commented).some(range => range.kind === "mdx-comment")).toBe(true);
    // The same command removes it again, and one undo does the same.
    expect(e.run()).toBe(text);
    e.run();
    expect(e.undo()).toBe(text);
  }
  // Code in an MDX document is not MDX. The command does not put a JSX comment inside it.
  const fenced = "```\nplain code\n```\n";
  expect(toggled(fenced, 6, 6, true).run()).not.toContain("{/*");
});

test("editor outline labels omit formatting and container marks", () => {
  const text = "> ## **Bold** and `x` [link](./path) ###\n\n- # **Nested** heading\n\n> Another\n> heading\n> ---";
  const state = EditorState.create({ doc: text, extensions: markdown({ base: markdownLanguage, extensions: [Strikethrough] }) });
  const labels: string[] = [];
  ensureSyntaxTree(state, text.length, 1000)!.iterate({ enter(ref) {
    if (/^(?:ATX|Setext)Heading/.test(ref.name)) labels.push(headingLabel(state.doc, ref.node));
  } });
  expect(labels).toEqual(["Bold and x link", "Nested heading", "Another heading"]);
});
