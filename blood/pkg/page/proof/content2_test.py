"""Tests for the repaired MDX scorer (content2.py). No document code runs."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import content
import content2


def old_check(raw, body):
    return content.inspect(raw, f"<article>{body}</article>".encode())


def new_check(raw, body, page=None, root=None):
    return content2.check(raw, f"<article>{body}</article>".encode(), page, root)


class ScorerRepairs(unittest.TestCase):
    def test_1_non_png_data_uri_images(self):
        raw = "Before\n\n![Auth screen](/img/auth.jpg)\n![Demo](/img/demo.gif)\n\nAfter"
        rendered = (
            'Before <img alt="Auth screen" src="data:image/jpeg;base64,AAAA">'
            '<img alt="Demo" src="data:image/gif;base64,R0lG"> After'
        )
        self.assertIn("picture", old_check(raw, rendered))
        self.assertEqual(new_check(raw, rendered), {"missing": {}, "wrong": {}})
        # Strictness: empty data URI or remote URL must still fail
        bad_empty = rendered.replace("AAAA", "")
        self.assertIn("picture", new_check(raw, bad_empty)["missing"])
        bad_remote = rendered.replace("data:image/jpeg;base64,AAAA", "https://example.org/auth.jpg")
        self.assertIn("picture", new_check(raw, bad_remote)["missing"])

    def test_2_alias_markdown_imports(self):
        with TemporaryDirectory() as d:
            root = Path(d).resolve()
            (root / "docs/quickstart").mkdir(parents=True)
            (root / "docs/quickstart/_step.mdx").write_text("Start the server now.")
            (root / "src/components").mkdir(parents=True)
            (root / "src/components/StayUpdated.mdx").write_text("Subscribe for updates.")
            page = root / "docs/guide/intro.mdx"
            page.parent.mkdir(parents=True)
            raw = (
                'import Step from "@site/docs/quickstart/_step.mdx";\n'
                'import Stay from "@/components/StayUpdated.mdx";\n\n'
                "Intro <Step /> <Stay /> Done."
            )
            rendered = "Intro Start the server now. Subscribe for updates. Done."
            self.assertIn("import", content.inspect(raw, f"<article>{rendered}</article>".encode(), page, root))
            self.assertEqual(new_check(raw, rendered, page, root), {"missing": {}, "wrong": {}})
            # Strictness: if imported words are missing, content2 must still fail
            self.assertIn("word", new_check(raw, "Intro Done.", page, root)["missing"])
            # Strictness: missing target file still flags import
            raw_missing = 'import Nope from "@site/docs/nope.mdx";\n\n<Nope />'
            self.assertIn("import", new_check(raw_missing, "Nope", page, root)["missing"])

    def test_3_literal_angle_brackets_not_raw_tag(self):
        raw_fm = '---\ntitle: "<Show>"\npreview: <BlockOverview name="x" showFiles>\n---\nBody text.'
        rendered_fm = (
            '<table><tr><th>title</th><td>"&lt;Show&gt;"</td></tr>'
            '<tr><th>preview</th><td>&lt;BlockOverview name="x" showFiles&gt;</td></tr></table>'
            "<p>Body text.</p>"
        )
        self.assertIn("raw tag", old_check(raw_fm, rendered_fm))
        self.assertEqual(new_check(raw_fm, rendered_fm), {"missing": {}, "wrong": {}})

        raw_esc = r"Pass \<jwt\> or &lt;unknown&gt; here."
        rendered_esc = "<p>Pass &lt;jwt&gt; or &lt;unknown&gt; here.</p>"
        self.assertIn("raw tag", old_check(raw_esc, rendered_esc))
        self.assertEqual(new_check(raw_esc, rendered_esc), {"missing": {}, "wrong": {}})

        raw_quoted = '<ParamField body="value" type="Array<unknown>" />'
        rendered_quoted = "<p><strong>value</strong> Array&lt;unknown&gt;</p>"
        self.assertEqual(new_check(raw_quoted, rendered_quoted), {"missing": {}, "wrong": {}})

        raw_mermaid = '```mermaid\nA --> B["<code>/mcp</code>"]\n```'
        rendered_mermaid = (
            '<svg class="mermaid"><text>&lt;code&gt;/mcp&lt;/code&gt;</text></svg>'
            '<pre>A --&gt; B["&lt;code&gt;/mcp&lt;/code&gt;"]</pre>'
        )
        self.assertEqual(new_check(raw_mermaid, rendered_mermaid), {"missing": {}, "wrong": {}})

        # Strictness: leaked JSX tag not in frontmatter, not escaped, not quoted still fails
        self.assertIn("raw tag", new_check("Hello", "Hello &lt;Demo /&gt;")["missing"])

    def test_4_literal_braces_in_frontmatter_and_prose(self):
        raw_fm = '---\napi: "POST https://{endpoint}/query/{ns}"\n---\nSend a request.'
        rendered_fm = '<table><tr><th>api</th><td>"POST https://{endpoint}/query/{ns}"</td></tr></table><p>Send a request.</p>'
        self.assertIn("braces", old_check(raw_fm, rendered_fm))
        self.assertEqual(new_check(raw_fm, rendered_fm), {"missing": {}, "wrong": {}})

        raw_attr = '<Accordion title="ENOENT and `${APPDATA}` on Windows">Check path.</Accordion>'
        rendered_attr = "<p><strong>ENOENT and `${APPDATA}` on Windows</strong></p><p>Check path.</p>"
        self.assertIn("braces", old_check(raw_attr, rendered_attr))
        self.assertEqual(new_check(raw_attr, rendered_attr), {"missing": {}, "wrong": {}})

        raw_nested = '<PropertiesTable content={[{ description: "Result: { a: Array<{ b: string }> }" }]} />'
        rendered_nested = "<p>Result: { a: Array&lt;{ b: string }&gt; }</p>"
        self.assertEqual(new_check(raw_nested, rendered_nested), {"missing": {}, "wrong": {}})

        raw_esc = r"Return \{ status: ok \}."
        rendered_esc = "<p>Return { status: ok }.</p>"
        self.assertIn("braces", old_check(raw_esc, rendered_esc))
        self.assertEqual(new_check(raw_esc, rendered_esc), {"missing": {}, "wrong": {}})

        # Strictness: leaked JSX expression must still fail braces
        self.assertIn("braces", new_check("Value <Card x={foo} />", "Value {foo}")["missing"])
        self.assertIn("braces", new_check("Alpha", "{Alpha}")["missing"])

    def test_5_dollar_prefixed_tags(self):
        raw = '<$Show if="sdk:dart">\n<TabPanel id="dart" label="Dart">\n\n```dart\nsignOut();\n```\n\n</TabPanel>\n</$Show>'
        rendered = "<p><small>$Show</small> <small>TabPanel</small> <strong>Dart</strong></p><pre>signOut();</pre>"
        self.assertIn("word", old_check(raw, rendered))
        self.assertEqual(new_check(raw, rendered), {"missing": {}, "wrong": {}})
        # Strictness: missing code inside <$Show> still fails
        self.assertIn("code", new_check(raw, "<p><strong>Dart</strong></p>")["missing"])

    def test_6_korean_link_adjacent_particle(self):
        raw = "아직 없다면 [설치 가이드](/ko/install)를 참조하세요."
        rendered = "<p>아직 없다면 설치 가이드를 참조하세요.</p>"
        self.assertIn("link", old_check(raw, rendered))
        self.assertEqual(new_check(raw, rendered), {"missing": {}, "wrong": {}})
        # Strictness: dropping a syllable or reordering still fails
        self.assertIn("word", new_check(raw, "<p>아직 없다면 설치 가이드 참조하세요.</p>")["missing"])
        self.assertIn("link", new_check(raw, "<p>아직 없다면 가이드를 설치 참조하세요.</p>")["missing"])

    def test_7_html_tag_inside_markdown_link_text(self):
        raw = 'See [Tokenized asset <span className="step">(step 4)</span>](/docs/tokens) now.'
        rendered = '<p>See <a href="/docs/tokens">Tokenized asset (step 4)</a> now.</p>'
        self.assertIn("link", old_check(raw, rendered))
        self.assertEqual(new_check(raw, rendered), {"missing": {}, "wrong": {}})
        # Strictness: dropping visible text inside the span still fails
        self.assertIn("link", new_check(raw, '<p>See <a href="/docs/tokens">Tokenized asset</a> now.</p>')["missing"])

    def test_8_fence_highlighter_switches_not_captions(self):
        raw = (
            "```ts disableCopy\nconst a = 1;\n```\n\n"
            '```tsx {{ mark: [5, 7] }}\nconst b = 2;\n```\n\n'
            '```ts title="app.ts" oxfmt:false\nconst c = 3;\n```'
        )
        rendered = (
            "<pre>const a = 1;</pre>"
            "<pre>const b = 2;</pre>"
            "<p><code>app.ts</code></p><pre>const c = 3;</pre>"
        )
        self.assertIn("caption", old_check(raw, rendered))
        self.assertEqual(new_check(raw, rendered), {"missing": {}, "wrong": {}})
        # Dynamic route brackets inside an explicit title must not emit an extra caption
        raw_route = '```astro title="src/pages/[id].astro"\nconst x = 1;\n```'
        rendered_route = "<p><code>src/pages/[id].astro</code></p><pre>const x = 1;</pre>"
        self.assertEqual(new_check(raw_route, rendered_route), {"missing": {}, "wrong": {}})
        # Strictness: real title caption still required, and bare caption still required
        self.assertIn("caption", new_check(raw, rendered.replace("app.ts", ""))["missing"])
        self.assertIn("caption", new_check("```ts unregister\nrun();\n```", "<pre>run();</pre>")["missing"])

    def test_9_multiline_link_reference_definition(self):
        raw = (
            "Fill the [grant application][app-form] today.\n\n"
            "[app-form]:\n"
            "  https://example.org/apply\n"
        )
        rendered = '<p>Fill the <a href="https://example.org/apply">grant application</a> today.</p>'
        self.assertIn("word", old_check(raw, rendered))
        self.assertEqual(new_check(raw, rendered), {"missing": {}, "wrong": {}})
        # Strictness: missing word in prose still fails
        self.assertIn("word", new_check(raw, "<p>Fill the grant application.</p>")["missing"])

    def test_10_head_block_skipped(self):
        raw = "<head>\n  <title>App Policy</title>\n  <meta name=\"x\" content=\"hidden\" />\n</head>\n\nVisible policy."
        rendered = "<p>Visible policy.</p>"
        self.assertIn("word", old_check(raw, rendered))
        self.assertEqual(new_check(raw, rendered), {"missing": {}, "wrong": {}})
        # Strictness: missing visible body still fails
        self.assertIn("word", new_check(raw, "<p>Other text.</p>")["missing"])

    def test_11_emoji_shortcode_rendered_as_unicode(self):
        raw = "- :white_check_mark: Fast builds\n- :x: Legacy IE11"
        rendered = "<ul><li>✅ Fast builds</li><li>❌ Legacy IE11</li></ul>"
        self.assertIn("word", old_check(raw, rendered))
        self.assertEqual(new_check(raw, rendered), {"missing": {}, "wrong": {}})
        # Literal Unicode emoji that is also a Unicode letter (ℹ U+2139) must match
        self.assertEqual(new_check("> ℹ️ Info here.", "<blockquote><p>ℹ️ Info here.</p></blockquote>"), {"missing": {}, "wrong": {}})
        # Strictness: dropping the emoji altogether still fails
        self.assertIn("word", new_check(raw, "<ul><li>Fast builds</li><li>Legacy IE11</li></ul>")["missing"])

    def test_12_ansi_escape_stripped_in_code(self):
        raw = "```ansi\n\x1b[0;4mRoute (app)\x1b[0m  12 kB\n```"
        rendered = "<pre>Route (app)  12 kB</pre>"
        self.assertIn("code", old_check(raw, rendered))
        self.assertEqual(new_check(raw, rendered), {"missing": {}, "wrong": {}})
        # Strictness: changing actual text on the line still fails
        self.assertIn("code", new_check(raw, "<pre>Other (app)  12 kB</pre>")["missing"])


class ShownWronglyChecks(unittest.TestCase):
    def test_a_unlabeled_conditional_branches(self):
        raw = (
            "Setup guide.\n\n"
            "<show when={props.framework === 'next'}>\nInstall Next.js plugin.\n</show>\n\n"
            "<show when={props.framework === 'astro'}>\nInstall Astro integration.\n</show>"
        )
        # No visible label naming each branch condition -> shown wrongly
        unlabeled = "<p>Setup guide.</p><p>Install Next.js plugin.</p><p>Install Astro integration.</p>"
        res = new_check(raw, unlabeled)
        self.assertIn("condition", res["wrong"])
        # Visible label at each branch naming the condition value -> passes
        labeled = (
            "<p>Setup guide.</p>"
            "<p><small>When: next</small></p><p>Install Next.js plugin.</p>"
            "<p><small>When: astro</small></p><p>Install Astro integration.</p>"
        )
        self.assertEqual(new_check(raw, labeled), {"missing": {}, "wrong": {}})

        # Fence-only conditional branches must still be caught when unlabeled
        raw_fence = (
            "Install:\n\n"
            "<show when={props.framework === 'next'}>\n```ts\nconst a = 1;\n```\n</show>\n\n"
            "<show when={props.framework === 'waku'}>\n```ts\nconst b = 2;\n```\n</show>"
        )
        unlabeled_fence = "<p>Install:</p><pre>const a = 1;</pre><pre>const b = 2;</pre>"
        self.assertIn("condition", new_check(raw_fence, unlabeled_fence)["wrong"])
        labeled_fence = (
            "<p>Install:</p>"
            "<p><small>next</small></p><pre>const a = 1;</pre>"
            "<p><small>waku</small></p><pre>const b = 2;</pre>"
        )
        self.assertEqual(new_check(raw_fence, labeled_fence), {"missing": {}, "wrong": {}})

        # TabPanel inside <$Show> provides a visible branch label even when earlier tabs repeat the same opening prose
        raw_tab = (
            '<TabPanel id="js" label="JavaScript">\nWhen your user signs in.\n```js\nsignIn();\n```\n</TabPanel>\n'
            '<$Show if="sdk:dart">\n<TabPanel id="dart" label="Flutter">\nWhen your user signs in.\n```dart\nsignInDart();\n```\n</TabPanel>\n</$Show>\n'
            '<$Show if="sdk:kotlin">\n<TabPanel id="kotlin" label="Kotlin">\nWhen your user signs in.\n```kotlin\nsignInKotlin();\n```\n</TabPanel>\n</$Show>\n'
            '<$Show if="sdk:csharp">\n<TabPanel id="csharp" label="C#">\nWhen your user signs in.\n```csharp\nSignInCSharp();\n```\n</TabPanel>\n</$Show>'
        )
        labeled_tab = (
            "<p><small>TabPanel</small> <strong>JavaScript</strong></p><p>When your user signs in.</p><pre>signIn();</pre>"
            "<p><small>$Show</small> <small>TabPanel</small> <strong>Flutter</strong></p><p>When your user signs in.</p><pre>signInDart();</pre>"
            "<p><small>$Show</small> <small>TabPanel</small> <strong>Kotlin</strong></p><p>When your user signs in.</p><pre>signInKotlin();</pre>"
            "<p><small>$Show</small> <small>TabPanel</small> <strong>C#</strong></p><p>When your user signs in.</p><pre>SignInCSharp();</pre>"
        )
        self.assertEqual(new_check(raw_tab, labeled_tab), {"missing": {}, "wrong": {}})
        # Unlabeled <$Show> without TabPanel still fails
        raw_show_bare = (
            '<$Show if="sdk:dart">\n```dart\nsignOut();\n```\n</$Show>\n'
            '<$Show if="sdk:swift">\n```swift\nsignOut()\n```\n</$Show>'
        )
        unlabeled_show_bare = "<p><small>$Show</small></p><pre>signOut();</pre><p><small>$Show</small></p><pre>signOut()</pre>"
        self.assertIn("condition", new_check(raw_show_bare, unlabeled_show_bare)["wrong"])

    def test_b_esm_code_shown_as_prose(self):
        raw = (
            "Intro.\n\n"
            "export async function Demo() {\n"
            "  return <div />\n"
            "}\n\n"
            "Outro."
        )
        leaked = "<p>Intro.</p><p>export async function Demo() { return }</p><p>Outro.</p>"
        self.assertIn("code_as_prose", new_check(raw, leaked)["wrong"])
        # Blood often wraps the leaked declaration line in inline <code> inside <p>
        leaked_inline_code = "<p>Intro.</p><p><code>export async function Demo() {</code><br/>return }</p><p>Outro.</p>"
        self.assertIn("code_as_prose", new_check(raw, leaked_inline_code)["wrong"])
        folded = (
            "<p>Intro.</p>"
            "<p><strong>Imports and exports</strong></p>"
            "<details><summary>…</summary><code>export async function Demo() {\n  return &lt;div /&gt;\n}</code></details>"
            "<p>Outro.</p>"
        )
        self.assertEqual(new_check(raw, folded), {"missing": {}, "wrong": {}})
        # Prose quoting an inline backtick export is not leaked ESM code
        prose_quote = "Use `export const x = 1` in your module."
        self.assertEqual(new_check(prose_quote, "<p>Use <code>export const x = 1</code> in your module.</p>"), {"missing": {}, "wrong": {}})

    def test_c_prose_swallowed_as_esm(self):
        raw = "**Migrate:**\n\n- import it over the original `source.generated.ts`.\n- run build."
        swallowed = (
            "<p><strong>Migrate:</strong></p><ul>"
            '<li><p><strong><span>Imports and exports</span></strong></p>'
            "<details><summary>…</summary><code>import it over the original `source.generated.ts`.</code></details></li>"
            "<li><p>run build.</p></li></ul>"
        )
        res = new_check(raw, swallowed)
        self.assertIn("prose_as_esm", res["wrong"])
        # Real import folded into Imports and exports is NOT wrong
        raw_ok = 'import { Box } from "./box"\n\nHello.'
        ok_html = (
            '<p><strong><span>Imports and exports</span></strong></p>'
            '<details><summary>…</summary><code>import { Box } from "./box"</code></details>'
            "<p>Hello.</p>"
        )
        self.assertEqual(new_check(raw_ok, ok_html), {"missing": {}, "wrong": {}})

    def test_d_diagnostic_replaces_page(self):
        raw = "Hello world."
        diag = "<p><strong>Line 12: Unclosed tag</strong></p><pre>Hello world.</pre>"
        res = new_check(raw, diag)
        self.assertIn("diagnostic", res["wrong"])
        # Normal prose mentioning a line number without diagnostic syntax is not wrong
        self.assertEqual(new_check("See line 12 for details.", "<p>See line 12 for details.</p>"), {"missing": {}, "wrong": {}})

    def test_gfm_extra_table_cell_not_shown_wrongly(self):
        raw = "| Name | Type |\n| --- | --- |\n| fn | (a | b) | extra |"
        rendered = "<table><tr><th>Name</th><th>Type</th></tr><tr><td>fn</td><td>(a</td></tr></table>"
        res = new_check(raw, rendered)
        self.assertEqual(res["wrong"], {})


if __name__ == "__main__":
    unittest.main()
