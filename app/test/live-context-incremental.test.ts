import { expect, test } from "bun:test";
import { EditorState } from "@codemirror/state";
import { ensureSyntaxTree } from "@codemirror/language";
import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { Tree } from "@lezer/common";
import { liveContext, scanLiveContext } from "../src/renderer/reference-context";
import { mdxSyntax, setMdxRanges } from "../src/renderer/mdx-syntax";
import { findMdxRanges } from "../src/shared/mdx-ranges";

// State and decorations only. No DOM, browser or Electron is started.
const previousWindow = Object.getOwnPropertyDescriptor(globalThis, "window");
Object.defineProperty(globalThis, "window", { value: {}, configurable: true });
const { liveDecorationField, setLiveViewport } = await import("../src/renderer/live");
if (previousWindow) Object.defineProperty(globalThis, "window", previousWindow);
else Reflect.deleteProperty(globalThis, "window");
const host = { baseUrl: () => null, openLink() {}, renderFragment: async () => ({ html: "", urls: {} }) };

const prose = "## Heading\n\nSome *emphasis*, `code`, a [link](https://example.test) and **bold** words[^1].\n\n- item one\n- item two\n\n";
const html = '## Heading <kbd>K</kbd>\n\nText <img src="a.png"> and a [ref][logo] with 1 < 2.\n\n<figure>\n<img src="b.png">\n</figure>\n\n> [logo]: ./logo.png\n>   "Title"\n\n- item <sub>x</sub>\n  - [nested]: ./n.png\n\n<a href="x"><img src="c.png"></a> tail <code>$x$</code>\n\n<div align="center">\n\n**Centered** text\n\n</div>\n\n| a | b <br> c |\n|---|---|\n| 1 | 2 |\n\n[logo]: ./second.png\n\n';
const fixtures: Record<string, string> = {
  prose: prose.repeat(40) + "\n[^1]: Note.\n",
  html: html.repeat(12),
  frontmatter: "---\ntitle: x\nlogo: '[logo]: ./meta.png'\n---\n\n" + html.repeat(6),
  unbalanced: '<div>\n\nopen forever\n\n<p align="center>\n\n<span title="oops\n\n' + html.repeat(6) + '\n\n<pre>\n\nnever closed\n\n' + prose.repeat(6),
  mdx: 'import Card from "./Card.astro";\n\n<Card title="x">\n\n[inside]: ./in.png\n\n</Card>\n\n' + html.repeat(6),
};
const inserts = ["x", "\n", "\n\n", "**", "```\n", "<div>", "</div>", '<img src="z.png">', '<a href="q">', "</a>", "<code>", "</code>", "<pre>", "</pre>", '"', "'", ">", "<", "<!--", "-->", "[new]: ./new.png\n", "[logo]: ./other.png\n", "> ", "- ", "---\n", "<figure>", "</figure>", "<p>", "</p>", "    "];

function compare(state: EditorState): string | null {
  const tree = ensureSyntaxTree(state, state.doc.length, 5000)!;
  const actual = liveContext(state, tree), expected = scanLiveContext(state, tree);
  for (const key of ["images", "codeHtml", "references", "hazards", "text"] as const) {
    if (JSON.stringify(actual[key]) !== JSON.stringify(expected[key])) return `${key}: ${JSON.stringify(actual[key])} != ${JSON.stringify(expected[key])}`;
  }
  if (JSON.stringify([...actual.definitions]) !== JSON.stringify([...expected.definitions])) return "definitions";
  return null;
}

test("the incremental Live context equals a whole-document scan after every seeded edit", () => {
  let seed = 4242, comparisons = 0, whole = 0, edits = 0;
  const rand = (max: number) => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed % max; };
  const iterate = Tree.prototype.iterate;
  let counting = false;
  Tree.prototype.iterate = function (options) { if (counting && options.from === undefined) whole++; return iterate.call(this, options); };
  try {
    for (const [name, doc] of Object.entries(fixtures)) {
      const field = liveDecorationField(host);
      let state = EditorState.create({ doc, extensions: [markdown({ base: markdownLanguage }), ...(name === "mdx" ? [mdxSyntax(findMdxRanges(doc))] : []), field] });
      expect(compare(state)).toBeNull();
      for (let step = 0; step < 400; step++) {
        // Start again from the clean fixture now and then, so most edits meet a document the incremental path accepts.
        if (step % 20 === 19) { state = state.update({ changes: { from: 0, to: state.doc.length, insert: doc } }).state; state.field(field); expect(compare(state)).toBeNull(); }
        const from = rand(state.doc.length + 1), kind = rand(10);
        const to = Math.min(state.doc.length, from + (kind === 0 ? rand(400) : kind < 4 ? rand(8) : 0));
        if (name === "mdx" && step % 23 === 0) state = state.update({ effects: setMdxRanges.of(findMdxRanges(state.doc.toString())) }).state;
        const changes = step % 29 === 0
          ? [{ from: Math.min(from, 5), insert: "y" }, { from, to, insert: inserts[rand(inserts.length)]! }].filter((change, i, all) => i === 0 ? all[1]!.from > 5 : true)
          : [{ from, to, insert: kind === 9 ? "" : inserts[rand(inserts.length)]! }];
        counting = true;
        state = state.update({ changes }).state;
        state.field(field);
        counting = false;
        edits++;
        const difference = compare(state);
        comparisons++;
        if (difference) throw new Error(`${name} step ${step} [${from},${to}]: ${difference}\n${state.doc.toString()}`);
      }
    }
  } finally { Tree.prototype.iterate = iterate; }
  console.log(`incremental context: ${comparisons} comparisons, ${edits - whole} of ${edits} hostile edits avoided a whole-document scan`);
  expect(comparisons).toBe(Object.keys(fixtures).length * 400);
  // The comparison only means something when the incremental path ran.
  expect(edits - whole).toBeGreaterThan(edits / 4);
  expect(whole).toBeLessThan(edits);
}, 120_000);

test("typing letters rescans only the edited block, and stays equal to a whole-document scan", () => {
  let seed = 77;
  const rand = (max: number) => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed % max; };
  const iterate = Tree.prototype.iterate;
  let whole = 0, counting = false;
  Tree.prototype.iterate = function (options) { if (counting && options.from === undefined) whole++; return iterate.call(this, options); };
  const rates: Record<string, string> = {};
  const words = ["Heading", "Text", "item", "tail", "with", "emphasis", "words"];
  try {
    for (const name of ["prose", "html", "frontmatter", "mdx"]) {
      const doc = fixtures[name]! + "\n\nHeading Text item tail with emphasis words\n", field = liveDecorationField(host);
      let state = EditorState.create({ doc, extensions: [markdown({ base: markdownLanguage }), ...(name === "mdx" ? [mdxSyntax(findMdxRanges(doc))] : []), field] });
      whole = 0;
      for (let step = 0; step < 300; step++) {
        // Type after ordinary words. A letter inside a tag would unbalance the HTML, which the first test covers.
        const text = state.doc.toString(), word = words[rand(words.length)]!;
        let at = text.indexOf(word, rand(text.length));
        if (at < 0) at = text.indexOf(word);
        at += word.length;
        counting = true;
        state = state.update({ changes: { from: at, insert: "x" } }).state;
        state.field(field);
        counting = false;
        const difference = compare(state);
        if (difference) throw new Error(`${name} step ${step} at ${at}: ${difference}`);
      }
      rates[name] = `${300 - whole}/300`;
      // None of these words sits inside an element that spans blocks, so no keystroke may fall back.
      expect(whole).toBe(0);
    }
  } finally { Tree.prototype.iterate = iterate; }
  console.log(`letters typed at random positions without a whole-document scan: ${JSON.stringify(rates)}`);
}, 120_000);

test("edits that reach back into the block above, or move the front matter edge, stay equal to a whole scan", () => {
  const cases: [string, { from: number; to?: number; insert: string }][] = [
    // The next line becomes the title of the definition above it.
    ['[logo]: ./a.png\nplain\n\n![x][logo]\n\nEnd', { from: 16, to: 21, insert: '"Title"' }],
    // A heading directly under a paragraph joins it once its marker goes.
    ['Text <img src="a.png">\n# Heading <img src="b.png">\n\nEnd', { from: 23, to: 25, insert: "" }],
    // Opening and closing a fence above definitions and HTML.
    ['Intro\n\n[logo]: ./a.png\n\n<img src="a.png">\n\nEnd', { from: 7, insert: "```\n" }],
    ['```\n[logo]: ./a.png\n\n<img src="a.png">\n```\n\nEnd', { from: 0, to: 4, insert: "" }],
    // The closing fence of the front matter goes, so a definition inside it starts to count.
    ['---\n[logo]: ./meta.png\n\ntitle: x\n---\n\n![x][logo]\n\nEnd', { from: 33, to: 36, insert: "xxx" }],
    ['[logo]: ./meta.png\n\ntitle: x\n---\n\n![x][logo]\n\nEnd', { from: 0, insert: "---\n" }],
    // An element that spans blocks is closed, opened and broken.
    ['<div align="center">\n\ntext\n\nmore\n\nEnd', { from: 32, insert: "</div>\n\n" }],
    ['<div align="center">\n\ntext\n\n</div>\n\nEnd', { from: 27, to: 33, insert: "" }],
    ['Text <code>a\n\nb</code> $x$\n\nEnd', { from: 5, to: 11, insert: "" }],
    ['A <span title="x\n\nB <img src="a.png">\n\nC\n\nEnd', { from: 37, insert: '">' }],
  ];
  for (const [doc, change] of cases) {
    const field = liveDecorationField(host);
    let state = EditorState.create({ doc, extensions: [markdown({ base: markdownLanguage }), field] });
    expect(compare(state)).toBeNull();
    state = state.update({ changes: change }).state; state.field(field);
    expect(compare(state)).toBeNull();
    state = state.update({ changes: { from: 0, to: state.doc.length, insert: doc } }).state; state.field(field);
    expect(compare(state)).toBeNull();
  }
});

test("Live tree work per keystroke does not grow with the document", () => {
  const iterate = Tree.prototype.iterate;
  let entered = 0, whole = 0, counting = false;
  Tree.prototype.iterate = function (options) {
    if (!counting) return iterate.call(this, options);
    if (options.from === undefined) whole++;
    const enter = options.enter;
    return iterate.call(this, { ...options, enter(node) { entered++; return enter(node); } });
  };
  const work: Record<string, { entered: number; whole: number; strings: number }> = {};
  try {
    for (const size of [25_000, 100_000, 240_000]) {
      const doc = prose.repeat(Math.ceil(size / prose.length)) + "\n[^1]: Note.\n";
      const field = liveDecorationField(host);
      let state = EditorState.create({ doc, extensions: [markdown({ base: markdownLanguage }), field] });
      const at = doc.indexOf("words", doc.length >> 1) + 5;
      state = state.update({ effects: setLiveViewport.of({ from: at - 3000, to: at + 3000 }), selection: { anchor: at } }).state;
      let strings = 0;
      entered = 0; whole = 0;
      for (let key = 0; key < 20; key++) {
        const text = state.doc.constructor.prototype.toString;
        counting = true;
        const tr = state.update({ changes: { from: at + key, insert: "x" }, selection: { anchor: at + key + 1 } });
        tr.newDoc.toString = function () { strings++; return text.call(this); };
        state = tr.state; state.field(field);
        counting = false;
      }
      work[size] = { entered: entered / 20, whole, strings };
    }
  } finally { Tree.prototype.iterate = iterate; }
  console.log(`Live tree nodes entered per keystroke: ${JSON.stringify(work)}`);
  for (const size of [100_000, 240_000]) {
    expect(work[size]!.whole).toBe(0);
    expect(work[size]!.strings).toBe(0);
    expect(work[size]!.entered).toBe(work[25_000]!.entered);
  }
  expect(work[25_000]!.whole).toBe(0);
}, 120_000);
