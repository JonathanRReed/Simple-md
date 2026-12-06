import { expect, test } from "bun:test";
import { EditorSelection, EditorState, type Transaction } from "@codemirror/state";
import { history, undo } from "@codemirror/commands";
import { ensureSyntaxTree } from "@codemirror/language";
import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { byteText, exactText, parseByteText } from "../src/renderer/byte-text";
import { editorText } from "../src/renderer/editor-text";
import { continueMarkup, indentListItem, outdentListItem, wrapSelection } from "../src/renderer/editor-bindings";
import { mdxSyntax } from "../src/renderer/mdx-syntax";
import { findMdxRanges } from "../src/shared/mdx-ranges";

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
test("list Tab declines where there is nothing to nest under, so the default binding still runs", () => {
  for (const [source, at] of [["1. a\n2. b", 2], ["plain text", 3], ["1. a\n   continued", 10], ["1. a\n   2. b", 9]] as const) {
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
});
test("the wrap declines with no selection, for other characters, and in code, metadata and JSX", () => {
  expect(wrapSelection(editor("a word b", 3).state(), "*")).toBeNull();
  for (const char of ["a", "(", "**", "#", "\n"]) expect(wrapSelection(editor("a word b", 2, 6).state(), char)).toBeNull();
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
