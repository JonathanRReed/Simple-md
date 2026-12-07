import { expect, test } from "bun:test";
import { EditorState, type Transaction } from "@codemirror/state";
import { history, undo } from "@codemirror/commands";
import { ensureSyntaxTree } from "@codemirror/language";
import { byteText, exactText, parseByteText } from "../src/renderer/byte-text";
import { editorText } from "../src/renderer/editor-text";
import { createMarkdownParser } from "../src/shared/markdown-parser";
import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { canPasteLink, labelEscapes, linkDestination, pasteLink } from "../src/renderer/paste-context";
import { mdxSyntax } from "../src/renderer/mdx-syntax";
import { findMdxRanges } from "../src/shared/mdx-ranges";

const editor = await Bun.file(new URL("../src/renderer/editor.ts", import.meta.url)).text();
const pasteSource = editor.slice(editor.indexOf("          paste(event, v) {"), editor.indexOf("          drop(event, v) {"));
const dropStart = editor.indexOf("          drop(event, v) {");
const dropSource = editor.slice(dropStart, editor.indexOf("        }),", dropStart));
const drop = new Function("IMAGE_TYPES", "importImages", `return ({${dropSource}}).drop;`)(/^image\//, () => { throw new Error("Unexpected image"); });
const paste = new Function("IMAGE_TYPES", "importImages", "pasteLink", `return ({${pasteSource}}).paste;`)(/^image\//, () => { throw new Error("Unexpected image"); }, pasteLink);

for (const [name, text, allowed] of [
  ["prose", "Replace old text", true],
  ["fence", '```js\nconst url = "old";\n```', false],
  ["inline code", "Use `old` here", false],
  ["destination", "[label](https://old.test)", false],
  ["frontmatter", "---\ntitle: old\n---\nText", false],
  ["JSX", '<Card title="old" />', false],
  ["expression", "Value {old}", false],
  ["ESM", 'import old from "module"', false],
] as const) test(`URL paste respects ${name}`, () => {
  const from = text.indexOf("old");
  const state = EditorState.create({ doc: text, selection: { anchor: from, head: from + 3 }, extensions: [markdown({ base: markdownLanguage }), mdxSyntax(findMdxRanges(text))] });
  expect(canPasteLink(state)).toBe(allowed);
  let pasted = state;
  const handled = paste({ clipboardData: { files: [], getData: () => "https://example.test" }, preventDefault() {} }, {
    get state() { return pasted; }, dispatch(spec: Parameters<EditorState["update"]>[0]) { pasted = pasted.update(spec).state; },
  });
  expect(handled).toBe(allowed);
  if (!handled) pasted = pasted.update({ changes: { from, to: from + 3, insert: "https://example.test" } }).state;
  expect(pasted.doc.toString()).toBe(text.slice(0, from) + (allowed ? "[old](https://example.test)" : "https://example.test") + text.slice(from + 3));
});

test("read-only paste does not import image files", () => {
  const state = EditorState.create({ doc: "Locked", extensions: EditorState.readOnly.of(true) });
  expect(paste({ clipboardData: { files: [{ type: "image/png" }], getData: () => "" } }, { state })).toBe(false);
  expect(drop({ dataTransfer: { files: [{ type: "image/png" }] } }, { state })).toBe(false);
});

const parser = createMarkdownParser();
// The one link a line of Markdown renders to: its destination and the plain text of its label.
function renderedLink(source: string): { href: string; text: string } | null {
  const tokens = parser.parseInline(source, {})[0]!.children!;
  const opens = tokens.filter(token => token.type === "link_open");
  if (opens.length !== 1 || tokens[0]!.type !== "link_open" || tokens.at(-1)!.type !== "link_close") return null;
  return { href: opens[0]!.attrGet("href")!, text: tokens.slice(1, -1).map(token => token.content).join("") };
}
const plainText = (source: string) => parser.parseInline(source, {})[0]!.children!.map(token => token.content).join("");
const destinations = [
  "https://example.test/releases/a(b", "https://example.test/a)b", "https://en.wikipedia.org/wiki/Foo_(bar)", "https://example.test/a(b(c)",
  "https://example.test/a)b(c", "https://example.test/<tag>", "https://example.test/a(b<c>", "https://example.test/path\\file",
  "https://example.test/a\\)b", "https://example.test/?q=1&copy;2&amp;3", "https://example.test/?a=[x]&b={y}", "https://example.test/a\"b'c",
  "https://example.test/a*b_c~d`e", "https://example.test/#frag(ment", "https://example.test/a\\", "https://example.test/(((",
];
const labels = ["Build notes", "a]b", "a[b", "[x]", "]][[", "ends with \\", "kept \\] escape", "x*y_z", "a `]` b", "a ``[`` b ] c", "two\nlines", "[[nested] open"];

test("a pasted URL becomes one valid link for awkward destinations and labels", () => {
  const linked = new Set<string>();
  for (const destination of destinations) for (const label of labels) {
    const text = `Intro\n\nBefore ${label} after.\n\nEnd`, from = text.indexOf(label);
    let state = EditorState.create({ doc: text, selection: { anchor: from, head: from + label.length }, extensions: [markdown({ base: markdownLanguage })] });
    const spec = pasteLink(state, destination);
    // Labels that already hold code or markup are left to an ordinary paste.
    if (!spec) { expect(canPasteLink(state)).toBe(false); continue; }
    state = state.update(spec).state;
    const paragraph = state.doc.toString().slice(7, state.doc.length - 5);
    const start = paragraph.indexOf("["), end = paragraph.lastIndexOf(")") + 1;
    expect(paragraph.slice(0, start)).toBe("Before ");
    expect(paragraph.slice(end)).toBe(" after.");
    const link = renderedLink(paragraph.slice(start, end).replace("\n", " "));
    if (!link) throw new Error(`Not one link: ${JSON.stringify(paragraph)}`);
    // markdown-it percent-encodes some punctuation. Decoded, the destination is the pasted URL, character for character.
    expect(decodeURI(link.href)).toBe(destination);
    expect(link.text).toBe(plainText(label.replace("\n", " ")));
    // Live preview reads the same range as one link with a destination.
    const tree = ensureSyntaxTree(state, state.doc.length, 1000)!;
    const node = tree.resolveInner(7 + start + 1, 1);
    let found = node;
    while (found.parent && found.name !== "Link") found = found.parent;
    expect([found.name, found.from, found.to, !!found.getChild("URL")]).toEqual(["Link", 7 + start, 7 + end, true]);
    linked.add(label);
  }
  console.log(`URL paste: ${destinations.length} destinations x ${linked.size} labels became links (${[...linked].map(label => JSON.stringify(label)).join(", ")})`);
  expect(linked.size).toBeGreaterThanOrEqual(7);
});

test("link helpers leave ordinary text alone", () => {
  expect(linkDestination("https://example.test/a_(b)?q=1&x=2#frag")).toBe("https://example.test/a_(b)?q=1&x=2#frag");
  expect(linkDestination("https://example.test/a(b")).toBe("<https://example.test/a(b>");
  expect(linkDestination("https://example.test/<a(b")).toBe("https://example.test/<a\\(b");
  for (const label of ["plain", "[balanced] pair", "kept \\] escape", "code `]`"]) expect(labelEscapes(label)).toEqual([]);
  expect(labelEscapes("a]b[c")).toEqual([1, 3]);
  expect(labelEscapes("tail\\")).toEqual([5]);
});

test("one undo restores the exact bytes after a URL paste, including a BOM and mixed line endings", () => {
  const source = "\uFEFFIntro\r\n\r\nBefore a]b\nmore after.\r\nEnd\r", parsed = parseByteText(source);
  const from = parsed.text.indexOf("a]b"), to = parsed.text.indexOf(" after");
  let state = EditorState.create({ doc: parsed.text, selection: { anchor: from, head: to }, extensions: [history(), byteText.init(() => parsed.format), editorText, markdown({ base: markdownLanguage })] });
  state = state.update(pasteLink(state, "https://example.test/a(b")!).state;
  expect(exactText(state)).toBe("\uFEFFIntro\r\n\r\nBefore [a\\]b\nmore](<https://example.test/a(b>) after.\r\nEnd\r");
  expect(state.field(editorText).text).toBe(exactText(state));
  expect(undo({ state, dispatch(tr: Transaction) { state = tr.state; } })).toBe(true);
  expect(exactText(state)).toBe(source);
});
