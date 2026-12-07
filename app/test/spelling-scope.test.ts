import { expect, test } from "bun:test";
import { EditorState } from "@codemirror/state";
import { ensureSyntaxTree } from "@codemirror/language";
import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { Tree } from "@lezer/common";
import { mdxRangesField, mdxSyntax } from "../src/renderer/mdx-syntax";
import { spellingExemptions } from "../src/renderer/spelling";
import { findMdxRanges } from "../src/shared/mdx-ranges";

function stateFor(text: string, mdx = false) {
  return EditorState.create({ doc: text, extensions: [markdown({ base: markdownLanguage }), ...(mdx ? [mdxSyntax([...findMdxRanges(text)])] : [])] });
}
// The text the spelling checker skips, in document order. A skipped line is shown whole.
function skipped(state: EditorState, from = 0, to = state.doc.length): string[] {
  const out: string[] = [];
  for (const cursor = spellingExemptions(state, [{ from, to }], ensureSyntaxTree(state, state.doc.length, 5000)!).iter(); cursor.value; cursor.next()) {
    expect(cursor.value.spec.attributes).toEqual({ spellcheck: "false" });
    out.push(cursor.from === cursor.to ? "line:" + state.doc.lineAt(cursor.from).text : state.sliceDoc(cursor.from, cursor.to));
  }
  return out;
}

test("the spelling checker skips code, addresses and HTML tags and nothing else", () => {
  for (const [text, expected] of [
    ["Plain prose with a mispeling.", []],
    ["Use `npm instal` here.", ["`npm instal`"]],
    ["A [labl](https://exampel.test/pth \"Titel\") link.", ["https://exampel.test/pth"]],
    ["Bare https://exampel.test/pth and <https://autolnk.test> and me@exampel.test.", ["https://exampel.test/pth", "https://autolnk.test", "me@exampel.test"]],
    ["![alt txt](./imge.png)", ["./imge.png"]],
    ["[ref]: https://exampel.test \"Titel\"", ["https://exampel.test"]],
    ["```js\nconst mispeled = 1\n```\n\nAfter.", ["line:```js", "line:const mispeled = 1", "line:```"]],
    ["Para\n\n    indnted code\n\nAfter.", ["line:    indnted code"]],
    ["Text <span clas=\"x\">innr</span> end.", ["<span clas=\"x\">", "</span>"]],
    ["<div algn=\"center\">\n  Helo wrld\n</div>\n\nAfter.", ["<div algn=\"center\">", "</div>"]],
    ["# Hedding\n\n- lst item\n\n> quoet", []],
  ] as const) expect(skipped(stateFor(text))).toEqual([...expected]);
});

test("only the lines on screen are examined", () => {
  const text = ("Prose with `code` and https://x.test here.\n\n```\nfenced\n```\n\n").repeat(2000);
  const state = stateFor(text), from = text.length >> 1, to = from + 4000;
  const iterate = Tree.prototype.iterate;
  let entered = 0;
  Tree.prototype.iterate = function (options) { const enter = options.enter; return iterate.call(this, { ...options, enter(node) { entered++; return enter(node); } }); };
  let found: number;
  try { found = skipped(state, from, to).length; } finally { Tree.prototype.iterate = iterate; }
  expect(found).toBeGreaterThan(100);
  expect(found).toBeLessThan(400);
  expect(entered).toBeLessThan(2000);
  // A fence that starts above the window still has its visible lines skipped, each one once.
  const lines = skipped(state, text.indexOf("fenced") + 2, text.indexOf("fenced") + 3);
  expect(lines).toEqual(["line:fenced"]);
});

test("MDX syntax is skipped and the Markdown inside an element is still checked", () => {
  const text = "import Card from \"./card\"\n\n<Card titel=\"x\">\n\nSome prse inside.\n\n</Card>\n\nValue {computd} here.\n";
  const state = stateFor(text, true);
  const off: string[] = [];
  for (const cursor = state.field(mdxRangesField).decorations.iter(); cursor.value; cursor.next()) {
    expect(cursor.value.spec.attributes).toEqual({ spellcheck: "false" });
    off.push(state.sliceDoc(cursor.from, cursor.to));
  }
  expect(off.join("|")).toContain("import Card from \"./card\"");
  expect(off.join("|")).toContain("{computd}");
  expect(off.some(part => part.includes("prse"))).toBe(false);
});
