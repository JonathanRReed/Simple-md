"""Run with python3 -B pkg/page/proof/content_test.py. No document code runs."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from content import inspect


def compare(raw, content):
    return inspect(raw, f"<article>{content}</article>".encode())


class Checks(unittest.TestCase):
    def test_words_links_and_order(self):
        raw = "One [second\nword](/not-prose) **two** two. 这是[链接](abc)！"
        self.assertEqual(compare(raw, "One <a>second word</a> two two. 这是<a>链接</a>！"), {})
        self.assertIn("link", compare(raw, "One second two two 这是链接"))
        self.assertIn("word", compare(raw, "One second word two 这是链接"))
        self.assertIn("word", compare("Alpha Beta", "Beta Alpha"))
        self.assertIn("word", compare("Alpha", "<details><code>Alpha</code></details>"))
        self.assertIn("metadata", compare("---\ntitle: Lake\n---\nWalk", "Walk"))

    def test_opaque_code(self):
        raw = 'Start\n\n```tsx title="demo.ts"\n<A>{data}</A>\nrun(2)\n```\n\nEnd'
        rendered = "Start <code>demo.ts</code><pre>&lt;A&gt;{data}&lt;/A&gt;\nrun(<span>2</span>)</pre> End"
        self.assertEqual(compare(raw, rendered), {})
        self.assertIn("code", compare(raw, rendered.replace("2", "3")))
        self.assertIn("caption", compare(raw, rendered.replace("demo.ts", "")))
        self.assertIn("word", compare(raw, "End " + rendered[:-4]))
        self.assertIn("code", compare("\n~~~\nstart()\n~~~", "start()"))
        self.assertEqual(compare("Show `<Chart />`", "Show <code>&lt;Chart /&gt;</code>"), {})

    def test_components(self):
        raw = """import Card from "./card.jsx"

{/* Skip me */}
<Card title="Bus stop" onClick={go}>Take the bus</Card>
![Sun](sun.png)
Return."""
        rendered = 'Bus stop Take the bus <img src="data:image/png;base64,abc" alt="Sun"> Return'
        self.assertEqual(compare(raw, rendered), {})
        self.assertIn("property", compare(raw, rendered.replace("stop", "")))
        self.assertIn("picture", compare(raw, rendered.replace("Sun", "Rain")))
        self.assertIn("picture", compare(raw, "Bus stop Take the bus Sun Return"))
        self.assertIn("live", compare("<Demo />", "Demo"))
        self.assertIn("unavailable", compare("A", "A unavailable"))
        self.assertEqual(compare("Service unavailable", "Service unavailable"), {})
        self.assertIn("diagnostic", compare("A", "Line 4: A"))
        self.assertIn("raw tag", compare("A", "&lt;Demo /&gt; A"))
        self.assertIn("braces", compare("A", "{A}"))

    def test_local_import(self):
        with TemporaryDirectory() as d:
            root = Path(d).resolve()
            page = root / "page.mdx"
            raw = 'import Box from "./box.mdx"\n\nA <Box /> B'
            (root / "box.mdx").write_text("Required")
            self.assertEqual(inspect(raw, b"<article>A Required B</article>", page, root), {})
            self.assertIn("word", inspect(raw, b"<article>A B</article>", page, root))


if __name__ == "__main__":
    unittest.main()
