import { expect, test } from "bun:test";
import { htmlToMarkdown } from "../src/shared/html-to-markdown";
import { createMarkdownParser } from "../src/shared/markdown-parser";
const cases: [string, string, string][] = [
  ["headings and paragraphs", "<h1>Title</h1><p>First</p><h6>Last</h6>", "# Title\n\nFirst\n\n###### Last"],
  ["marks", "<p><strong>bold</strong> <em>italic</em> <del>gone</del> <code>a|b</code></p>", "**bold** *italic* ~~gone~~ `a|b`"],
  ["Docs inline styles", '<b style="font-weight:normal"><span style="font-weight:700">Bold</span> <span style="font-style:italic;text-decoration:line-through">gone</span></b>', "**Bold** ~~*gone*~~"],
  ["URLs and images", '<p><a href="https://example.test/a?q=1&amp;b=2">Link</a><img src="https://example.test/a.png" alt="Image"></p>', "[Link](https://example.test/a?q=1&b=2)![Image](https://example.test/a.png)"],
  ["URL punctuation", '<a href="https://example.test/a)b">Link</a>', "[Link](https://example.test/a%29b)"],
  ["blocked schemes become text", '<a href="javascript:alert(1)">Safe</a><img src="data:text/html,bad" alt="Alt">', "SafeAlt"],
  ["relative image", '<img src="/images/a b.png">', "![](/images/a%20b.png)"],
  ["language and backticks", '<div class="highlight"><pre><code class="language-ts">const a = `x`;\n```\n</code></pre></div>', "````ts\nconst a = `x`;\n```\n````"],
  ["GitHub highlighted code", '<div class="highlight highlight-source-js"><pre><span class="pl-k">const</span> x = 1;</pre></div>', "```js\nconst x = 1;\n```"],
  ["language on pre", '<pre class="language-rust"><code>fn main() {}</code></pre>', "```rust\nfn main() {}\n```"],
  ["inline backtick", '<code>`x`</code>', "`` `x` ``"],
  ["quote and rule", "<blockquote><p>One</p><p>Two</p></blockquote><hr>", "> One\n>\n> Two\n\n---"],
  ["task list", '<ul class="contains-task-list"><li><input type="checkbox" checked>Done</li><li><input type="checkbox">Todo</li></ul>', "- [x] Done\n- [ ] Todo"],
  ["ordered starts", "<ol start='4'><li>Four</li><li value='8'>Eight</li></ol>", "4. Four\n8. Eight"],
  ["table pipes and alignment", '<table><tr><th>A</th><th style="text-align:RIGHT">B</th></tr><tr><td>a|b</td><td><strong>yes</strong></td></tr></table>', "| A | B |\n| --- | ---: |\n| a\\|b | **yes** |"],
  ["unknown elements", "<unknown>Keep <mark>this</mark></unknown>", "Keep this"],
  ["entities and escaping", "<p>&lt;script&gt; &amp; *plain* [word]</p>", "\\<script> & \\*plain\\* \\[word\\]"],
];
for (const [name, html, markdown] of cases) test(name, () => expect(htmlToMarkdown(html)).toBe(markdown));
const parser = createMarkdownParser();
for (const html of [
  '<ul><li><p>Outer</p><ul><li><p>Inner <strong>bold</strong></p><ol><li>Deep</li></ol></li></ul><p>Tail</p></li><li>Next</li></ul>',
  '<div class="markdown prose"><h2>Chat answer</h2><ol><li><p>First</p><ul><li>Nested</li></ul></li><li>Second</li></ol><pre><code class="language-python">print(1)\n</code></pre></div>',
  '<meta charset="utf-8"><b id="docs-internal-guid-x" style="font-weight:normal"><p dir="ltr"><span style="font-weight:700">Title</span></p><p><span>A&nbsp;paragraph</span></p></b>',
]) test(`messy output retains nested content: ${html.slice(0, 35)}`, () => {
  const converted = htmlToMarkdown(html);
  const tokens = parser.parse(converted, {});
  const rendered = parser.renderer.render(tokens, parser.options, {});
  expect(converted).not.toContain("<");
  if (html.includes("Deep")) {
    expect(rendered).toContain("<ol>"); expect(rendered).toContain("<ul>"); expect(rendered).toContain("Deep"); expect(rendered).toContain("Tail");
    expect(tokens.filter(token => token.type === "list_item_open").map(token => token.level)).toEqual([1, 3, 5, 1]);
  }
  if (html.includes("language-python")) expect(converted).toContain("```python\nprint(1)\n```");
  if (html.includes("docs-internal")) expect(converted).toBe("**Title**\n\nA paragraph");
});

for (const [cell, expected] of [
  ['a\\|b', 'a\\|b'],
  ['<code>a\\|{b} *</code>', '<code>a\\|{b} *</code>'],
]) test(`table conversion retains literal backslashes before pipes: ${cell}`, () => {
  const converted = htmlToMarkdown(`<table><tr><th>Value</th></tr><tr><td>${cell}</td></tr></table>`);
  expect(parser.render(converted)).toContain(`<td>${expected}</td>`);
});

test("clipboard drops page metadata, executable content and comments", () => {
  expect(htmlToMarkdown('<html><head><title>Doc1</title><style>p {margin:0}</style></head><body><!-- Word --><p>Hello <b>world</b></p><script>alert(1)</script><template>Hidden</template></body></html>')).toBe('Hello **world**');
  for (const tag of ['title', 'style', 'script', 'template']) expect(htmlToMarkdown(`<${tag}>Junk</${tag}><p>Body</p>`)).toBe('Body');
});
test("plain paragraph starts stay prose after hard breaks and inline boundaries", () => {
  for (const text of ['1. text', '2) text', '# heading', '> quote', '- item', '+ item', '---', '===', '~~~', '    code']) {
    const html = `<p>Previous<br>${text}</p>`;
    const converted = htmlToMarkdown(html);
    const rendered = parser.render(converted);
    expect(rendered).toContain('<p>Previous<br>');
    for (const tag of ['<h', '<ul', '<ol', '<blockquote', '<pre', '<hr']) expect(rendered).not.toContain(tag);
    expect(rendered).toContain(text.trim().replace(/>/g, "&gt;"));
  }
  expect(htmlToMarkdown('<p>1. text</p>')).toBe('1\\. text');
  expect(parser.render(htmlToMarkdown('<p><span>1</span>. text</p>'))).toContain('<p>1. text</p>');
  expect(parser.render(htmlToMarkdown('<p>~~literal~~ and $5 and $6</p>'))).not.toContain('<s>');
});

test("clipboard HTML preserves spaces and formatting across styled runs", () => {
  for (const [html, visible] of [
    ["<p><span>Hello</span><span> world</span></p>", "<p>Hello world</p>"],
    ['<p>Hello<a href="https://e.com"> world</a></p>', '<p>Hello <a href="https://e.com">world</a></p>'],
    ['<p><span>The</span><span style="font-weight:700"> quick</span><span> fox</span></p>', "<p>The <strong>quick</strong> fox</p>"],
    ["<p>x<i> y</i></p>", "<p>x <em>y</em></p>"],
    ['<b>"quoted"</b>bar', '<p><strong>&quot;quoted&quot;</strong>bar</p>'],
    ["5 &amp;copy; 6", "<p>5 &amp;copy; 6</p>"],
    ["<h2>Line<br>two</h2>", "<h2>Line two</h2>"],
    ["<p><b>one</b><b>two</b></p>", "<p><strong>one</strong><strong>two</strong></p>"],
  ]) expect(parser.render(htmlToMarkdown(html!)).trim()).toBe(visible);
});

test("a nested clipboard list stays tight", () => {
  expect(parser.render(htmlToMarkdown("<ul><li>a<ul><li>b</li></ul></li></ul>"))).toContain("<li>a\n<ul>");
});

test("explicit paste prefers a rectangular HTML table and uses its first row as the header", async () => {
  const { pasteAsMarkdown } = await import("../src/shared/html-to-markdown");
  const html = "<div><table><tr><td>色</td><td>Size</td></tr><tr><td>x|y</td><td></td></tr></table></div>";
  expect(pasteAsMarkdown(html, "Other\tHeaders\n1\t2").text).toBe("| 色 | Size |\n| --- | --- |\n| x\\|y |  |");
});

test("explicit paste preserves TSV cells and keeps ordinary HTML conversion", async () => {
  const { pasteAsMarkdown } = await import("../src/shared/html-to-markdown");
  const text = "名前\tIcon\tNotes\r\n\t🐈\ta|b\r\n";
  const table = "| 名前 | Icon | Notes |\n| --- | --- | --- |\n|  | 🐈 | a\\|b |";
  expect(pasteAsMarkdown("", text).text).toBe(table);
  expect(pasteAsMarkdown('<table><tr><td colspan="3">Merged</td></tr></table>', text).text).toBe(table);
  expect(pasteAsMarkdown("", "This sentence has\tan incidental tab.").text).toBe("");
  expect(pasteAsMarkdown("", "a\tb\nc\td\te").text).toBe("");
  expect(pasteAsMarkdown("", "\tQ1\tQ2\nNorth\t1\t2").text).toBe("|  | Q1 | Q2 |\n| --- | --- | --- |\n| North | 1 | 2 |");
  expect(pasteAsMarkdown("<p><i>Prose</i></p>", "Prose").text).toBe("*Prose*");
  expect(pasteAsMarkdown("", "").text).toBe("");
});

test("a mixed HTML selection keeps its prose and all tables", async () => {
  const { pasteAsMarkdown } = await import("../src/shared/html-to-markdown");
  const table = "<table><tr><td>A</td><td>B</td></tr></table>";
  expect(pasteAsMarkdown(`<h2>Notes</h2>${table}<p>Between</p>${table}<p>End</p>`, "x\ty\n1\t2")).toEqual({
    text: "## Notes\n\n| A | B |\n| --- | --- |\n\nBetween\n\n| A | B |\n| --- | --- |\n\nEnd", table: false,
  });
});

test("irregular HTML tables fall back to padded Markdown without dropping cells", async () => {
  const { pasteAsMarkdown } = await import("../src/shared/html-to-markdown");
  for (const cell of ["<td>", '<td colspan="2">', '<td rowspan="2">']) {
    expect(pasteAsMarkdown(`<table><tr><th>A</th><th>B</th></tr><tr>${cell}Data</td></tr></table>`, "A B\nData")).toEqual({
      text: "| A | B |\n| --- | --- |\n| Data |  |", table: true,
    });
  }
});

test("tab-indented code keeps its HTML conversion and is not detected as plain TSV", async () => {
  const { pasteAsMarkdown } = await import("../src/shared/html-to-markdown");
  const code = "\tfirst()\n\tsecond()";
  expect(pasteAsMarkdown(`<pre><code>${code}</code></pre>`, code)).toEqual({ text: `\`\`\`\n${code}\n\`\`\``, table: false });
  expect(pasteAsMarkdown("", code)).toEqual({ text: "", table: false });
  expect(pasteAsMarkdown("<p>Visible</p>", "first\tsecond\nthird\tfourth")).toEqual({ text: "Visible", table: false });
});
