"""Run here with python -m unittest lost_words_test (requires lxml)."""
from collections import Counter
import unittest

from lost_words import check, over


class LostWords(unittest.TestCase):
    def test_good_and_deleted_lines(self):
        src = """---
title: Metadata
---
import View from 'site'
<!-- hidden -->
<View label="Read this">
Repeat 12
Repeat 12
[site](https://example.org/path)
![blue boat](boat.png)
</View>
""" + "\x60\x60\x60sql\nSELECT 42\n\x60\x60\x60\n[ref]: unused"
        page = """<article><details><code>&lt;View label="Read this"&gt;</code></details>
<p>Repeat 12</p>
<p>Repeat 12</p>
<a href="https://example.org/path">site</a>
<img alt="blue boat">
<pre><code>SE<span>LECT</span> 42</code></pre></article>"""
        self.assertEqual(check(src, page), ([], []))
        edited = page.replace("<p>Repeat 12</p>", "", 1).replace('alt="blue boat"', '')
        lost, extra = check(src, edited)
        self.assertCountEqual([w for _, _, w in lost], ["repeat", "12", "blue", "boat"])
        self.assertFalse(extra)

    def test_angles_and_warning_scope(self):
        src = "<https://a.org/> <https://a.org/> <me@example.org> Option<usize>"
        page = """<article><strong>Line 1: Unclosed tag</strong>
<code>&lt;https://a.org/&gt;</code> Option invented</article>"""
        lost, extra = check(src, page)
        self.assertCountEqual([w for _, _, w in lost], ["https://a.org/", "me@example.org", "usize"])
        self.assertIn("invented", extra)
        self.assertEqual(check("<https://a.org/> <https://a.org/>",
                               '<article><a href="https://a.org/">https://a.org/</a></article>')[0],
                         [(1, "angle-address", "https://a.org/")])

    def test_code_and_literal_attributes(self):
        src = '<img alt="proof" title="caption"> <Card label="label"/>\n\n~~~\n<x> 29\n~~~'
        lost, _ = check(src, '<article>Picture unavailable</article>')
        self.assertCountEqual([w for _, _, w in lost], ["proof", "caption", "label", "x", "29"])

    def test_controls_and_content(self):
        good = """~~~ts {{ filename: 'index.ts', mark: [7] }}
load()
~~~
~~~mdx 'title="Highlight"'
x
~~~"""
        self.assertEqual(check(good, '<article>index.ts<pre>load()</pre><pre>x</pre></article>'),
                         ([], []))
        src = '<File name="schema.yml"></File><Badge link="https://example.org/api"/>'
        lost, _ = check(src, '<article/>', mdx=False)
        self.assertCountEqual([w for _, _, w in lost], ["schema", "yml", "https://example.org/api"])

    def test_limits(self):
        limits = "open pages 10\nopen label 2\n"
        def counts(**kw):
            return Counter({("open", k): n for k, n in {"pages": 10, **kw}.items()})
        self.assertEqual(over(counts(label=2, extra=9), limits), [])
        self.assertEqual(over(counts(label=3), limits), ["open label: 3 pages, at most 2"])
        self.assertEqual(over(counts(alt=1), limits), ["open alt: 1 pages, at most 0"])
        self.assertEqual(over(counts(pages=9), limits), ["open: 9 pages, expected 10"])


if __name__ == "__main__":
    unittest.main()
