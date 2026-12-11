import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { expect, test } from "bun:test";
import { EditorState } from "@codemirror/state";
import { history, undo, undoDepth } from "@codemirror/commands";
import { githubStrikethrough, inlineTransaction, type FormatKind } from "../src/renderer/inline-commands";
import { byteText, parseByteText, exactText } from "../src/renderer/byte-text";
import { editorText } from "../src/renderer/editor-text";
import { mdxSyntax } from "../src/renderer/mdx-syntax";
import { editorMdxRanges } from "../src/renderer/mdx-positions";
import { findMdxRanges } from "../src/shared/mdx-ranges";
function stateFor(text: string, anchor = 0, head?: number, mdx = false) {
  const parsed = parseByteText(text);
  const ranges = mdx ? findMdxRanges(text) : undefined;
  return EditorState.create({ doc: parsed.text, selection: { anchor, head: head ?? parsed.text.length }, extensions: [history(), byteText.init(() => parsed.format), editorText, markdown({ base: markdownLanguage, extensions: githubStrikethrough }), ...(ranges ? [mdxSyntax(editorMdxRanges(text, { ranges: [...ranges], error: ranges.error }))] : [])] });
}
for (const [kind, mark] of [["bold", "**"]] satisfies [FormatKind, string][]) {
  for (const ending of ["", "\n", "\r\n"]) test(`${kind} preserves final newline ${JSON.stringify(ending)}`, () => {
    let state = stateFor(`Hello${ending}`);
    state = state.update(inlineTransaction(state, kind)!).state;
    expect(exactText(state)).toBe(`${mark}Hello${mark}${ending}`);
    expect(undoDepth(state)).toBe(1);
    undo({ state, dispatch(tr) { state = tr.state; } });
    expect(exactText(state)).toBe(`Hello${ending}`);
  });
}
test("link insertion keeps selected mixed endings and selects its URL", () => {
  let state = stateFor("\uFEFFone\r\ntwo\nlast");
  state = state.update(inlineTransaction(state, "link")!).state;
  expect(exactText(state)).toBe("\uFEFF[one\r\ntwo\nlast](url)");
  expect(state.sliceDoc(state.selection.main.from, state.selection.main.to)).toBe("url");
});
test("empty inline insertions and removals retain the final-newline state", () => {
  let state = stateFor("Hello\r\n", 6, 6);
  state = state.update(inlineTransaction(state, "bold")!).state;
  expect(exactText(state)).toBe("Hello\r\n****\r\n");
  state = state.update(inlineTransaction(state, "bold")!).state;
  expect(exactText(state)).toBe("Hello\r\n\r\n");
  expect(applied("****", "bold", 2, 2).text).toBe("");
  expect(applied("a****b", "bold", 3, 3).text).toBe("ab");
});
test("inline commands leave read-only state and newline-only selections alone", () => {
  expect(inlineTransaction(stateFor("\n"), "bold")).toBeNull();
  const parsed = parseByteText("Hello");
  const state = EditorState.create({ doc: parsed.text, extensions: [byteText.init(() => parsed.format), editorText, EditorState.readOnly.of(true)] });
  for (const kind of ["bold", "italic", "strike", "code", "link"] satisfies FormatKind[]) expect(inlineTransaction(state, kind)).toBeNull();
});

const applied = (text: string, kind: FormatKind, anchor: number, head: number) => {
  let state = stateFor(text, anchor, head);
  const spec = inlineTransaction(state, kind);
  if (spec) state = state.update(spec).state;
  return { text: exactText(state), selected: state.sliceDoc(state.selection.main.from, state.selection.main.to), state };
};
test("Italic and Bold count the asterisks instead of trading one style for the other", () => {
  for (const [text, kind, anchor, head, expected] of [
    ["**word**", "italic", 2, 6, "***word***"],
    ["**word**", "italic", 0, 8, "***word***"],
    ["*word*", "bold", 1, 5, "***word***"],
    ["*word*", "bold", 0, 6, "***word***"],
    ["***word***", "italic", 3, 7, "**word**"],
    ["***word***", "bold", 3, 7, "*word*"],
    ["***word***", "italic", 0, 10, "**word**"],
    ["***word***", "bold", 0, 10, "*word*"],
    ["*word*", "italic", 1, 5, "word"],
    ["**word**", "bold", 2, 6, "word"],
    ["*word*", "italic", 0, 6, "word"],
    ["**word**", "bold", 0, 8, "word"],
    ["word", "italic", 0, 4, "*word*"],
    ["- item", "bold", 2, 6, "- **item**"],
    ["* item", "italic", 2, 6, "* *item*"],
  ] satisfies [string, FormatKind, number, number, string][]) {
    const result = applied(text, kind, anchor, head);
    expect(result.text).toBe(expected);
    expect(undoDepth(result.state)).toBe(1);
  }
  // Each pair of toggles returns to the start.
  for (const kind of ["bold", "italic"] satisfies FormatKind[]) {
    const once = applied("a word here", kind, 2, 6);
    const twice = inlineTransaction(once.state, kind)!;
    expect(exactText(once.state.update(twice).state)).toBe("a word here");
  }
});
test("Code picks a fence longer than any backtick run inside and toggles back", () => {
  for (const [text, expected] of [["a`b", "``a`b``"], ["`a", "`` `a ``"], ["a``b`c", "```a``b`c```"], ["plain", "`plain`"], [" both ", "`  both  `"]] as const) {
    const once = applied(text, "code", 0, text.length);
    expect(once.text).toBe(expected);
    expect(once.selected).toBe(text);
    const twice = once.state.update(inlineTransaction(once.state, "code")!).state;
    expect(exactText(twice)).toBe(text);
    expect(twice.sliceDoc(twice.selection.main.from, twice.selection.main.to)).toBe(text);
  }
  const long = "`".repeat(10) + " edge";
  const once = applied("Before " + long + " after", "code", 7, 7 + long.length);
  expect(exactText(once.state.update(inlineTransaction(once.state, "code")!).state)).toBe("Before " + long + " after");
  expect(applied("``a`b``", "code", 0, 7).text).toBe("a`b");
  expect(applied("", "code", 0, 0).text).toBe("``");
  expect(applied("``", "code", 1, 1).text).toBe("");
});
test("Link escapes a bracket that would end the label and still selects the URL", () => {
  for (const [text, expected] of [["a]b", "[a\\]b](url)"], ["a[b", "[a\\[b](url)"], ["[x] y", "[[x] y](url)"], ["tail\\", "[tail\\\\](url)"], ["code `]` ok", "[code `]` ok](url)"], ["plain", "[plain](url)"]] as const) {
    const result = applied(text, "link", 0, text.length);
    expect(result.text).toBe(expected);
    expect(result.selected).toBe("url");
    expect(undoDepth(result.state)).toBe(1);
    let state = result.state;
    undo({ state, dispatch(tr) { state = tr.state; } });
    expect(exactText(state)).toBe(text);
  }
  const empty = applied("", "link", 0, 0);
  expect(empty.text).toBe("[](url)");
  expect(empty.state.selection.main.empty).toBe(true);
  expect(empty.state.selection.main.head).toBe(1);
});

test("formatting selected whitespace and multiple paragraphs produces valid markup", () => {
  expect(applied("say hello world", "bold", 4, 10).text).toBe("say **hello** world");
  expect(applied("one\r\n\r\ntwo", "bold", 0, 8).text).toBe("**one**\r\n\r\n**two**");
  expect(applied('x"quoted"y', "bold", 1, 9).text).toBe('**x"quoted"y**');
});

test("format commands unwrap single tildes and underscores", () => {
  expect(applied("a ~gone~ b", "strike", 3, 7).text).toBe("a gone b");
  expect(applied("a _word_ b", "italic", 3, 7).text).toBe("a word b");
});

test("formatting removes only matched emphasis delimiters", () => {
  for (const [text, kind, selected, expected] of [
    ["foo_bar_baz", "italic", "bar", "foo_*bar*_baz"],
    ["foo*bar*baz", "italic", "bar", "foobarbaz"],
    ["foo**bar*baz", "italic", "bar", "foo***bar**baz"],
    ["\\*word*", "italic", "word", "\\**word**"],
    ["___word___", "italic", "word", "__word__"],
    ["`**word**`", "bold", "word", "`****word****`"],
    ["~~word~", "strike", "word", "~~~~word~~~"],
    ["- *item*", "italic", "*item*", "- item"],
    ["> ***quote***", "bold", "***quote***", "> *quote*"],
  ] satisfies [string, FormatKind, string, string][]) {
    const from = text.indexOf(selected);
    expect(applied(text, kind, from, from + selected.length).text).toBe(expected);
  }
});

test("formatting unwraps one span across lines before wrapping each line", () => {
  for (const [text, kind, selected, expected] of [
    ["**one\ntwo**", "bold", "**one\ntwo**", "one\ntwo"],
    ["**one\ntwo**", "bold", "one\ntwo", "one\ntwo"],
    ["***one\ntwo***", "bold", "***one\ntwo***", "*one\ntwo*"],
    ["_one\ntwo_", "italic", "_one\ntwo_", "one\ntwo"],
    ["~~one\ntwo~~", "strike", "~~one\ntwo~~", "one\ntwo"],
    ["~one\ntwo~", "strike", "~one\ntwo~", "one\ntwo"],
    ["> **one\n> two**", "bold", "> **one\n> two**", "> one\n> two"],
    ["- **one\n  two**", "bold", "- **one\n  two**", "- one\n  two"],
    ["*one\n\n two*", "italic", "*one\n\n two*", "**one*\n\n *two**"],
  ] satisfies [string, FormatKind, string, string][]) {
    const from = text.indexOf(selected);
    const result = applied(text, kind, from + selected.length, from);
    expect(result.text).toBe(expected);
    expect(result.state.selection.main.anchor).toBeGreaterThan(result.state.selection.main.head);
    expect(undoDepth(result.state)).toBe(1);
  }
  const mixed = applied("**one\r\ntwo\rthree**", "bold", 0, "**one\ntwo\nthree**".length);
  expect(mixed.text).toBe("one\r\ntwo\rthree");
});

test("bold across multiple blocks keeps the heading, quote and list markers", () => {
  const source = "# Title #\n\n> Quote\n\n- List";
  expect(applied(source, "bold", 0, source.length).text).toBe("# **Title** #\n\n> **Quote**\n\n- **List**");
});

for (const [kind, mark] of [["bold", "**"], ["italic", "*"], ["strike", "~~"]] as const) {
  test(`${kind} changes only the prose in a selection across Markdown blocks`, () => {
    const metadata = "---\ntitle: Keep me\n---";
    const protectedBlocks = [
      "```ts\nconst x = 1\n```", "~~~\ntilde code\n~~~", "    indented code",
      "$$\nx = y\n$$", "> $$\n> x = y\n> $$", "- $$\n  x = y\n  $$", "***", "| Header |\n| --- |\n| Cell |",
      "[label]: https://example.test", "<div>\nHTML block\n</div>",
    ];
    const prose = ["Opening", "Title\n=====", "> Quote", "- [ ] Task", "End"];
    const source = [metadata, ...prose.slice(0, 2), ...protectedBlocks, ...prose.slice(2)].join("\n\n");
    const wrap = (text: string) => mark + text + mark;
    const expected = [metadata, wrap("Opening"), wrap("Title") + "\n=====", ...protectedBlocks,
      "> " + wrap("Quote"), "- [ ] " + wrap("Task"), wrap("End")].join("\n\n");
    expect(applied(source, kind, 0, source.length).text).toBe(expected);
  });

  test(`${kind} applies to all prose in a mixed selection and removes from all on the next toggle`, () => {
    const source = `${mark}one\ntwo${mark}\n\nthree`;
    const once = applied(source, kind, 0, source.length);
    expect(once.text).toBe(`${mark}one\ntwo${mark}\n\n${mark}three${mark}`);
    expect(exactText(once.state.update(inlineTransaction(once.state, kind)!).state)).toBe("one\ntwo\n\nthree");
  });
}

test("an inline MDX expression or element does not stop formatting its line", () => {
  const source = "Hello {name}, <b>welcome</b>";
  const bold = (from: number, to: number) => {
    const state = stateFor(source, from, to, true);
    const spec = inlineTransaction(state, "bold");
    return spec ? exactText(state.update(spec).state) : source;
  };
  expect(bold(0, 5)).toBe("**Hello** {name}, <b>welcome</b>");
  expect(bold(0, source.length)).toBe(`**${source}**`);
  // A marker is never written inside the expression's code.
  expect(bold(0, source.indexOf("me}"))).toBe(source);
});

test("bold skips MDX imports and JSX lines while formatting Markdown children", () => {
  const source = 'import Note from "./Note";\n\n<Note tone="plain">\n\nInside\n\n</Note>\n\nOutside';
  const state = stateFor(source, 0, source.length, true);
  const result = state.update(inlineTransaction(state, "bold")!).state;
  expect(exactText(result)).toBe(source.replace("Inside", "**Inside**").replace("Outside", "**Outside**"));
});
