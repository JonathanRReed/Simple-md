import { expect, test } from "bun:test";
import { createRenderCore } from "../src/shared/render-core";
import { resolveAuthorUrl } from "../src/shared/url-resolver";

const core = createRenderCore({ urls: () => ({ baseUrl: "file:///project/docs/", rootUrl: "file:///project/" }) });
const html = async (source: string) => (await core.renderMarkdown(source, "/project/docs/readme.md")).html;

test("GFM keeps punctuation and recognizes www and extended email without fuzzy domains", async () => {
  const result = await html('"quotes" -- --- ...\n\n<www.example.org> www.example.org/a(b)). a.b-c_d@a_b.example.org. http://localhost:3000\n\nexample.org a@b.c- a@b.c_ `www.code.org` [www.label.org](next.md)');
  expect(result).toContain('&quot;quotes&quot; -- --- ...');
  for (const href of ["http://www.example.org", "http://www.example.org/a(b)", "mailto:a.b-c_d@a_b.example.org", "http://localhost:3000"]) expect(result).toContain(`href="${href}"`);
  expect(result.match(/<a /g)).toHaveLength(5);
  expect(result).toContain('<code dir="ltr">www.code.org</code>');
  expect(result).toContain('href="file:///project/docs/next.md"');
});

test("single and double tilde delimiters pair by length and leave longer runs literal", async () => {
  const result = await html("~one~ ~~two~~ ~**bold**~ ~mismatch~~ ~~~literal~~~");
  expect(result).toContain("<del>one</del>");
  expect(result).toContain("<del>two</del>");
  expect(result).toContain("<del><strong>bold</strong></del>");
  expect(result).toContain("~mismatch~~ ~~~literal~~~");
});

test("GFM table cells preserve Unicode space, escaped pipes and padding", async () => {
  const result = await html("| a | b |\n| :--- | ---: |\n| `x\\|y` | **value**    | extra |\n| only |\n");
  expect(result).toContain('<th style="text-align:left">a</th>');
  expect(result).toContain('<code dir="ltr">x|y</code>');
  expect(result).toContain("<strong>value</strong>   ");
  expect(result).not.toContain("extra");
  expect(result).toContain('<td style="text-align:right"></td>');
  expect(await html("a | b\n--- | --- | ---\nx | y")).not.toContain("<table");
  expect(await html("> | a | b |\n> | --- | --- |\n> | x | y |")).toContain("<td>x</td>");
});

test("parsed heading text uses github-slugger Unicode and collision rules", async () => {
  const result = await html("# [Hello](next.md) **world** `code` <em>text</em> ![omit](a.png) :smile:\n\n# 😄\n\n# 😄\n\n# Café\n\n# Café\n\n# Café-1\n\n# A　B");
  const ids = [...result.matchAll(/<h\d[^>]*id="([^"]+)"/g)].map((m) => m[1]);
  expect(ids).toEqual(["user-content-hello-world-code-text--", "user-content-", "user-content--1", "user-content-café", "user-content-café-1", "user-content-café-1-1", "user-content-ab"]);
});

test("Unicode emoji expand from GitHub aliases while code and custom images stay text", async () => {
  const result = await html(":smile: :it: :label: :+1: :octocat: :unknown:\n\n`:smile:`\n\n<code>:smile:</code>");
  expect(result).toContain("😄 🇮🇹 🏷️ 👍 :octocat: :unknown:");
  expect(result).toContain('<code dir="ltr">:smile:</code>');
  expect(result).toContain("<code>:smile:</code>");
});

test("all GitHub math forms render with source annotations and isolated macros", async () => {
  const result = await html("Inline $x$ and $`\\sqrt{\\$4}`$.\n\n$$\n\\begin{matrix}1 & 2 \\\\ 3 & 4\\end{matrix}\n$$\n\n```math\n\\sqrt{x+2}\n```\n\nEscaped \\$x\\$ and `$y$`.\n\n<code>$z$</code>\n\n$\\gdef\\mymacro{secret}\\mymacro$\n\n$\\mymacro$");
  expect(result.match(/class="katex-display"/g)).toHaveLength(2);
  expect(result).toContain('encoding="application/x-tex">x</annotation>');
  expect(result).toContain('encoding="application/x-tex">\\sqrt{\\$4}</annotation>');
  expect(result).toContain("Escaped $x$ and");
  expect(result).toContain('<code dir="ltr">$y$</code>');
  expect(result).toContain("<code>$z$</code>");
  expect(result).toContain("\\mymacro");
  expect(result).not.toContain('href="secret"');
  expect(await html("$\\href{https://example.org}{unsafe}$")).not.toContain("<a ");
});

test("double-dollar math followed by text at the start of a paragraph stays text, as on GitHub", async () => {
  const labelled = await html("$$\\mathbf{x} = 1.$$ :eqlabel:`eq_x`");
  expect(labelled).not.toContain("katex");
  expect(labelled).toContain("$$\\mathbf{x} = 1.$$");
  expect(await html("The value $$x^2$$ is inline.")).toContain('encoding="application/x-tex">x^2</annotation>');
});

test("references share URL resolution and footnotes preserve first-use order and repeated backrefs", async () => {
  const result = await html("[Next][n] ![Image][i]\n\nFirst[^b], repeat[^b], second[^a].\n\n[n]: other.md#Caf%C3%A9\n[i]: image.png#gh-dark-mode-only\n[^a]: Alpha\n[^b]: Bravo");
  expect(result).toContain('href="file:///project/docs/other.md#Caf%C3%A9"');
  expect(result).toContain('src="file:///project/docs/image.png#gh-dark-mode-only"');
  expect(result).toContain('id="user-content-fnref-1-2"');
  expect(result).toContain('href="#user-content-fnref-1-2"');
  expect(result).toContain('aria-label="Back to reference 1-2"');
  expect(result.indexOf("Bravo")).toBeLessThan(result.indexOf("Alpha"));
  expect(resolveAuthorUrl("other.md#section", "anchor", { baseUrl: "file:///project/docs/" })).toBe("file:///project/docs/other.md#section");
  expect(resolveAuthorUrl("https://github.com/owner/repo/blob/main/image.svg#gh-light-mode-only", "resource")).toBe("https://github.com/owner/repo/raw/main/image.svg#gh-light-mode-only");
});

test("frontmatter becomes inert GitHub tables with bounded YAML aliases and escaped values", async () => {
  const result = await html('---\ntitle: Test\ntags: [one, two]\nnested: {key: "<img onerror=x>"}\n---\nBody');
  expect(result).toContain("<th>title</th><td>Test</td>");
  expect(result).toContain("<td><div>one</div></td><td><div>two</div></td>");
  expect(result).toContain("&lt;img onerror=x&gt;");
  expect(result).not.toContain("<img");
  expect(await html("---\na: &a [*a]\n---\nBody")).toContain("<pre>");
});

test("plain-delimited TeX preserves escaped currency symbols", async () => {
  const result = await html(String.raw`$\sqrt{\$4} = 2$ and \$4.`);
  expect(result).toContain(String.raw`encoding="application/x-tex">\sqrt{\$4} = 2</annotation>`);
  expect(result).toContain(" and $4.");
  expect(await html(String.raw`<code>$\sqrt{\$4}$</code>`)).toContain("<code>$\\sqrt{$4}$</code>");
});

test("escaped-dollar math keeps paired emphasis delimiters as TeX", async () => {
  const result = await html(String.raw`$\text{*sample* and **bold**} + \$4$ with *literal emphasis*`);
  expect(result).toContain(String.raw`encoding="application/x-tex">\text{*sample* and **bold**} + \$4</annotation>`);
  expect(result).toContain("with <em>literal emphasis</em>");
  const crossing = await html(String.raw`$x *y + \$4$ z*`);
  expect(crossing).toContain(String.raw`$x <em>y + $4$ z</em>`);
});

test("escaped-dollar math cannot consume a Markdown link or code span", async () => {
  const link = await html(String.raw`[$5](https://example.com/?price=\$5)$`);
  expect(link).toContain('<a href="https://example.com/?price=$5">$5</a>$');
  const code = await html(String.raw`$5 and ` + "`a\\$b`" + "$");
  expect(code).toContain('$5 and <code dir="ltr">a\\$b</code>$');
  expect(await html(String.raw`$5 and $10 or \$4.`)).toBe('<p dir="auto">$5 and $10 or $4.</p>\n');
});

test("bare URLs retain query entities and leave closing quotes outside the anchor", async () => {
  for (const entity of ["&amp;", "&#38;", "&#x26;"]) {
    const result = await html(`See https://example.com/?first=1${entity}second=2" now.`);
    expect(result).toContain('<a href="https://example.com/?first=1&amp;second=2">https://example.com/?first=1&amp;second=2</a>&quot; now.');
  }
  expect(await html('See https://example.com/docs" now.')).toContain('href="https://example.com/docs">https://example.com/docs</a>&quot; now.');
});

test("an encoded equals sign stays in a bare URL query", async () => {
  for (const entity of ["&#61;", "&#x3D;", "&equals;"]) {
    const result = await html(`See https://example.com/?a${entity}1&amp;b=2&quot; now.`);
    expect(result).toContain('<a href="https://example.com/?a=1&amp;b=2">https://example.com/?a=1&amp;b=2</a>&quot; now.');
  }
  expect(await html("https://example.com/?value&#61;")).toContain('<a href="https://example.com/?value=">https://example.com/?value=</a>');
  expect(await html("https://example.com/?value&#61;&#x3D;1&quot; now")).toContain('<a href="https://example.com/?value==1">https://example.com/?value==1</a>&quot; now');
  expect(await html("https://example.com/?value&#61;&amp;other&equals;")).toContain('<a href="https://example.com/?value=&amp;other=">');
  expect(await html("https://example.com&#61; text")).toContain('<a href="https://example.com">https://example.com</a>= text');
});

test("an unsupported XMPP address stays literal", async () => {
  const result = await html("xmpp:foo@bar.baz/txt@bin.com and foo@bar.baz");
  expect(result).toContain("xmpp:foo@bar.baz/txt@bin.com and");
  expect(result.match(/<a /g)).toHaveLength(1);
});

test("GFM table cells retain Unicode spaces inside parsed containers", async () => {
  for (const source of [
    "> | a | b |\n> | --- | --- |\n> | alpha  | bravo  |",
    "- > | a | b |\n  > | --- | --- |\n  > | alpha  | bravo  |",
    "- | a | b |\n  | --- | --- |\n  | alpha  | bravo  |",
  ]) {
    const table = await html(source);
    expect(table).toContain("<td>alpha </td>");
    expect(table).toContain("<td>bravo </td>");
  }
});

test("a heading with the footnote label text keeps a distinct fragment", async () => {
  const result = await html("# Footnote label\n\nOne[^a].\n\n[^a]: Note.");
  const label = result.match(/<h2 class="sr-only" id="([^"]+)"/)?.[1];
  expect(result).toContain('<h1 dir="auto" id="user-content-footnote-label">');
  expect(label).toBeDefined();
  expect(label).not.toBe("user-content-footnote-label");
  expect(result).toContain(`aria-describedby="${label}"`);
});

test("warm footnote blocks use the current document's label ID", async () => {
  const text = "Annotated sentence[^warm].\n\n[^warm]: Warm render.";
  const before = await html(text);
  expect(before).toContain('aria-describedby="user-content-footnote-label"');
  const after = await html("# Footnote label\n\n" + text);
  expect(after).toContain('aria-describedby="user-content-footnote-label-1"');
  expect(after).toContain('id="user-content-footnote-label-1">Footnotes</h2>');
  expect(await html(text)).toBe(before);
});

test("a math fence with extra info retains its ordinary code controls", async () => {
  const result = await html("```math extra\nx\n```");
  expect(result).toContain('class="copy-code"');
  expect(result).toContain("<pre");
  expect(result).not.toContain("katex");
});

test("GitHub file previews recognize space-padded frontmatter fences", async () => {
  const source = "--- \r\ntitle: Metadata title\r\n---   \r\n\r\n# Body heading\r\n";
  const result = await core.renderBlocks(source, "/project/docs/readme.md");
  expect(result.title).toBe("Metadata title");
  expect(result.blocks[0]?.html).toContain("<th>title</th><td>Metadata title</td>");
  expect(result.blocks[1]?.sourceRange).toEqual([4, 5]);
});
