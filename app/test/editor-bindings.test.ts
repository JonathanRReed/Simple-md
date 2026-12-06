import { expect, test } from "bun:test";
import { EditorState, type Transaction } from "@codemirror/state";
import { history, undo } from "@codemirror/commands";
import { ensureSyntaxTree } from "@codemirror/language";
import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { byteText, exactText, parseByteText } from "../src/renderer/byte-text";
import { editorText } from "../src/renderer/editor-text";
import { continueMarkup, indentListItem, outdentListItem } from "../src/renderer/editor-bindings";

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
