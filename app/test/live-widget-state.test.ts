import { expect, test } from "bun:test";
import { EditorState } from "@codemirror/state";
import { ensureSyntaxTree } from "@codemirror/language";
import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { createRenderCore } from "../src/shared/render-core";
import { mdxSyntax } from "../src/renderer/mdx-syntax";
import { findMdxRanges } from "../src/shared/mdx-ranges";

// State/decorations only. No DOM, browser, clipboard or Electron is started.
const previousWindow = Object.getOwnPropertyDescriptor(globalThis, "window");
Object.defineProperty(globalThis, "window", { value: {}, configurable: true });
const { fenceOffset, buildLiveDecorations, liveDecorationField } = await import("../src/renderer/live");
if (previousWindow) Object.defineProperty(globalThis, "window", previousWindow);
else Reflect.deleteProperty(globalThis, "window");
const core = createRenderCore();
const host = { baseUrl: () => null, openLink() {}, renderFragment: (text: string) => core.renderFragment(text, undefined) };
function stateFor(text: string, mdx = true) {
  const state = EditorState.create({ doc: text, selection: { anchor: text.length }, extensions: [markdown({ base: markdownLanguage }), ...(mdx ? [mdxSyntax(findMdxRanges(text))] : [])] });
  ensureSyntaxTree(state, text.length, 1000);
  return state;
}
function widgets(decorations: ReturnType<typeof buildLiveDecorations>) {
  const values: { from: number; to: number; widget: { kind?: string; source?: string; tex?: string; references?: string; eq(other: unknown): boolean } }[] = [];
  for (const cursor = decorations.iter(); cursor.value; cursor.next()) if (cursor.value.spec.widget) values.push({ from: cursor.from, to: cursor.to, widget: cursor.value.spec.widget });
  return values;
}
test("real Live widgets carry reference context and invalidate on a distant definition edit", () => {
  const source = '![Logo][logo]\n\n| Link |\n| --- |\n| [Site][site] |\n\n' + 'filler\n\n'.repeat(40) + '[logo]: ./old.png\n[site]: https://old.test\n\nEnd';
  const field = liveDecorationField(host);
  let state = EditorState.create({ doc: source, selection: { anchor: source.length }, extensions: [markdown({ base: markdownLanguage }), field] });
  const before = widgets(state.field(field).decorations).filter(item => ['image', 'table'].includes(item.widget.kind ?? ''));
  expect(before).toHaveLength(2);
  for (const { widget } of before) expect(widget.references).toContain(widget.kind === 'image' ? './old.png' : 'https://old.test');
  state = state.update({ changes: [...source.matchAll(/old/g)].map(match => ({ from: match.index, to: match.index + 3, insert: 'new' })) }).state;
  const after = widgets(state.field(field).decorations).filter(item => ['image', 'table'].includes(item.widget.kind ?? ''));
  expect(after).toHaveLength(2);
  after.forEach(({ widget }, i) => { expect(widget.references).toContain(widget.kind === 'image' ? './new.png' : 'https://new.test'); expect(widget.eq(before[i]!.widget)).toBe(false); });
});
test("real Live math widgets use Read extraction and reject code, metadata, destinations and MDX", () => {
  for (const raw of ['$x^2$', '$`x^2`$', '$$x^2$$', '$`\\sqrt{\\$4}`$']) {
    const state = stateFor(`Before ${raw} after\n\nEnd`);
    const math = widgets(buildLiveDecorations(state, host)).filter(item => item.widget.tex !== undefined);
    expect(math.map(item => item.widget.tex)).toEqual([raw.includes('sqrt') ? '\\sqrt{\\$4}' : 'x^2']);
  }
  for (const text of ['`$x$`\n\nEnd', '```js\n$x$\n```\n\nEnd', '---\ntitle: $x$\n---\n\nEnd', '[Link](https://test/$x$)\n\nEnd', '<Card>{$x$}</Card>\n\nEnd']) {
    expect(widgets(buildLiveDecorations(stateFor(text), host)).filter(item => item.widget.tex !== undefined)).toEqual([]);
  }
});

test("plain Markdown HTML code excludes Live math, including multiline code elements", () => {
  for (const text of ['Before <code>$x$</code> after\n\nEnd', 'Before <code>\n$x$\n</code> after\n\nEnd']) expect(widgets(buildLiveDecorations(stateFor(text, false), host)).filter(item => item.widget.tex !== undefined)).toEqual([]);
});

test("moving a document invalidates Live resource URLs without changing source", () => {
  const state = stateFor('![Logo](./logo.png)\n\nEnd');
  let base = 'file:///old/';
  const changingHost = { ...host, baseUrl: () => base };
  const [before] = widgets(buildLiveDecorations(state, changingHost));
  base = 'file:///new/';
  const [after] = widgets(buildLiveDecorations(state, changingHost));
  expect(after!.widget.eq(before!.widget)).toBe(false);
});

test("a definition edit invalidates only the widgets that use it", () => {
  const source = '![One][one]\n\n![Two][two]\n\n| Link |\n| --- |\n| [Site][site] |\n\n' + 'filler\n\n'.repeat(20) + '[one]: ./one.png\n[two]: ./two.png\n[site]: https://site.test\n\nEnd';
  const field = liveDecorationField(host);
  let state = EditorState.create({ doc: source, selection: { anchor: source.length }, extensions: [markdown({ base: markdownLanguage }), field] });
  const before = widgets(state.field(field).decorations);
  const at = source.indexOf('./one.png');
  state = state.update({ changes: { from: at, to: at + 9, insert: './new.png' } }).state;
  const after = widgets(state.field(field).decorations);
  const invalidated = after.filter((item, i) => !item.widget.eq(before[i]!.widget));
  console.log(`definition edit: ${invalidated.length}/${before.length} widgets require rendering`);
  expect(before).toHaveLength(3); expect(after).toHaveLength(3); expect(invalidated).toHaveLength(1);
  expect(after[0]!.widget.references).toBe('[one]: ./new.png');
  expect(after[1]!.widget.references).toBe('[two]: ./two.png');
  expect(after[2]!.widget.references).toBe('[site]: https://site.test');
});

test("an empty link label stays visible source and the caret can leave it", () => {
  for (const text of ['Intro\n\nSee [](https://example.com) here.\n\nEnd', 'Intro\n\n[](#anchor)\n\nEnd', 'Intro\n\n[]()\n\nEnd']) {
    const decorations = buildLiveDecorations(stateFor(text, false), host);
    const at = text.indexOf('[](');
    let hidden = false;
    decorations.between(at, at + 3, (_from, _to, value) => { if (!value.spec.class && !value.spec.widget) hidden = true; });
    expect(hidden).toBe(false);
  }
  const text = 'Intro\n\nSee [](url) here.\n\nEnd';
  const field = liveDecorationField(host);
  // The Link command leaves "url" selected. Moving away must be an ordinary selection change.
  let state = EditorState.create({ doc: text, selection: { anchor: text.indexOf('url'), head: text.indexOf('url') + 3 }, extensions: [markdown({ base: markdownLanguage }), field] });
  state = state.update({ selection: { anchor: 0 } }).state;
  expect(state.selection.main.head).toBe(0);
  state = state.update({ changes: { from: 0, insert: 'x' } }).state;
  expect(state.doc.sliceString(0, 6)).toBe('xIntro');
});

// Every decoration as text: hidden ranges, marks with their link target, line classes and widgets.
function shown(text: string, cursor = text.length): string {
  // Order within one position is the range set's business, so compare sorted.
  const state = EditorState.create({ doc: text, selection: { anchor: cursor }, extensions: [markdown({ base: markdownLanguage })] });
  ensureSyntaxTree(state, text.length, 1000);
  const out: string[] = [];
  for (const cursor = buildLiveDecorations(state, host).iter(); cursor.value; cursor.next()) {
    const spec = cursor.value.spec;
    const what = spec.widget ? `widget:${spec.widget.kind ?? spec.widget.constructor.name}` : spec.class ? `${spec.class}${spec.attributes?.["data-href"] ? `=${spec.attributes["data-href"]}` : ""}${spec.attributes?.["data-footnote"] ? `=${spec.attributes["data-footnote"]}` : ""}` : "hide";
    out.push(`${what}[${cursor.from},${cursor.to}]`);
  }
  return out.sort().join(" | ");
}
const all = (...items: string[]) => items.sort().join(" | ");
test("Live renders what sits inside a link label, and shows the source again under the caret", () => {
  expect(shown("[`code`](https://x.test) tail\n\nEnd")).toBe(all("hide[0,1]", "cm-link=https://x.test[1,7]", "cm-inline-code[1,7]", "hide[1,2]", "hide[6,7]", "hide[7,24]"));
  expect(shown("[**bold**](https://x.test) tail\n\nEnd")).toBe(all("hide[0,1]", "cm-link=https://x.test[1,9]", "cm-strong[1,9]", "hide[1,3]", "hide[7,9]", "hide[9,26]"));
  expect(shown("[**bold**](https://x.test) tail\n\nEnd", 4)).toBe(all("cm-link-source[0,26]", "cm-strong[1,9]"));
});
test("Live gives indented code the code look and leaves its text alone", () => {
  expect(shown("Para\n\n    code *line*\n    two\n\nEnd")).toBe(all("cm-codeblock cm-codeblock-first[6,6]", "cm-codeblock cm-codeblock-last[22,22]"));
});
test("Live makes bare URLs and autolinks links, with the address they open", () => {
  expect(shown("See https://y.test/a here\n\nEnd")).toBe(all("cm-link=https://y.test/a[4,20]"));
  expect(shown("See www.z.test here\n\nEnd")).toBe(all("cm-link=http://www.z.test[4,14]"));
  expect(shown("Mail c@d.io now\n\nEnd")).toBe(all("cm-link=mailto:c@d.io[5,11]"));
  expect(shown("Auto <https://x.test> here\n\nEnd")).toBe(all("hide[5,6]", "cm-link=https://x.test[6,20]", "hide[20,21]"));
  expect(shown("Auto <https://x.test> here\n\nEnd", 8)).toBe(all("cm-link=https://x.test[6,20]"));
  expect(shown("Mail <a@b.co> now\n\nEnd")).toBe(all("hide[5,6]", "cm-link=mailto:a@b.co[6,12]", "hide[12,13]"));
  // A destination is not a second link, and a URL in code is code.
  expect(shown("[x](https://x.test) `https://y.test`\n\nEnd")).toBe(all("hide[0,1]", "cm-link=https://x.test[1,2]", "hide[2,19]", "cm-inline-code[20,36]", "hide[20,21]", "hide[35,36]"));
});
test("Live resolves reference links against the document and leaves undefined brackets alone", () => {
  const defs = "\n\n[ref]: https://x.test \"T\"\n[Two Words]: <./a b.md>\n\nEnd";
  expect(shown("See [text][ref] here" + defs)).toBe(all("hide[4,5]", "cm-link=https://x.test[5,9]", "hide[9,15]"));
  expect(shown("See [ref] here" + defs)).toBe(all("hide[4,5]", "cm-link=https://x.test[5,8]", "hide[8,9]"));
  expect(shown("See [REF][] here" + defs)).toBe(all("hide[4,5]", "cm-link=https://x.test[5,8]", "hide[8,11]"));
  expect(shown("See [a `b`][two  words] here" + defs)).toBe(all("hide[4,5]", "cm-link=./a b.md[5,10]", "cm-inline-code[7,10]", "hide[7,8]", "hide[9,10]", "hide[10,23]"));
  expect(shown("See [text][ref] here" + defs, 6)).toBe(all("cm-link-source[4,15]"));
  expect(shown("See [nolabel] and [x][missing] here" + defs)).toBe("");
});
test("Live marks footnote references and note labels without hiding them", () => {
  expect(shown("Text[^1] here.\n\n[^1]: The note.\n\nEnd")).toBe(all("cm-footnote-ref=1[4,8]", "cm-footnote-ref=1[16,20]"));
  expect(shown("Text[^long-name] here.\n\nEnd")).toBe(all("cm-footnote-ref=long-name[4,16]"));
});
test("Live strikes text between single tildes, as Read does", () => {
  expect(shown("A ~gone~ word.\n\nEnd")).toBe(all("hide[2,3]", "cm-strike[2,8]", "hide[7,8]"));
  expect(shown("A ~two words~ here.\n\nEnd")).toBe(all("hide[2,3]", "cm-strike[2,13]", "hide[12,13]"));
  expect(shown("A ~gone~ word.\n\nEnd", 4)).toBe(all("cm-strike[2,8]"));
  expect(shown("A ~~gone~~ word.\n\nEnd")).toBe(all("cm-strike[2,10]", "hide[2,4]", "hide[8,10]"));
  for (const text of ["About ~5 and ~10 items.\n\nEnd", "A `~code~` span.\n\nEnd", "```\n~code~\n```\n\nEnd", "Path https://x.test/~user/~x here\n\nEnd", "A \\~not~ struck.\n\nEnd"]) expect(shown(text)).not.toContain("cm-strike");
});

test("a click in rendered fenced code maps to the same character of the source", () => {
  // Each case: the source of the block, the text the rendered code shows, and a marker for the clicked character.
  for (const [source, rendered] of [
    ["```js\nconst a = 1;\n\n  let b = 2;\n```", "const a = 1;\n\n  let b = 2;\n"],
    ["~~~~\nplain <b>\n~~~~", "plain <b>\n"],
    ["```\n\tindented with a tab\n```", "\tindented with a tab\n"],
    // In a list the fence is indented, and in a quote every line has a marker. The rendered code has neither.
    ["```sh\n  one\n  two\n  ```", "one\ntwo\n"],
    ["```\n> quoted\n> \n> last\n> ```", "quoted\n\nlast\n"],
    // No closing fence yet.
    ["```\nstill typing", "still typing\n"],
  ] as const) {
    for (let at = 0; at < rendered.length; at++) {
      const offset = fenceOffset(source, rendered, at);
      if (offset === null) throw new Error(`No offset for ${JSON.stringify(source)} at ${at}`);
      // The same character, or the end of the same line.
      if (rendered[at] === "\n") expect(source[offset] ?? "\n").toBe("\n");
      else expect(source[offset]).toBe(rendered[at]!);
      expect(source.slice(0, offset).split("\n").length - 1).toBe(rendered.slice(0, at).split("\n").length);
    }
    // Below the last line: the end of the last line of code, never the closing fence.
    const end = fenceOffset(source, rendered, rendered.length)!;
    expect(source.slice(0, end).split("\n").length - 1).toBe(rendered.split("\n").length - 1);
  }
  // Rendered text that is not the source, such as a diagram, gives no offset.
  expect(fenceOffset("```mermaid\ngraph TD\n```", "something else\n", 3)).toBeNull();
});

test("the first Live decorations cover the region the view is about to show", () => {
  const text = Array.from({ length: 900 }, (_, i) => `## Section ${i}\n\nSome **bold** text.\n\n`).join("");
  const count = (initial?: { from: number; to: number }) => {
    const field = liveDecorationField(host, initial);
    const state = EditorState.create({ doc: text, extensions: [markdown({ base: markdownLanguage }), field] });
    const inside = (from: number, to: number) => { let n = 0; state.field(field).decorations.between(from, to, () => { n++; }); return n; };
    return { top: inside(0, 8_000), deep: inside(24_000, 26_000), viewport: state.field(field).viewport };
  };
  // A document that opens at the top, as before.
  expect(count().top).toBeGreaterThan(100);
  expect(count().deep).toBe(0);
  // A tab that comes back scrolled down.
  const returning = count({ from: 24_000, to: 26_000 });
  expect(returning.deep).toBeGreaterThan(50);
  expect(returning.top).toBe(0);
  // A region past the end of a shorter document is clipped, not an error.
  expect(count({ from: 10_000_000, to: 10_002_000 }).viewport).toEqual({ from: text.length, to: text.length });
});
