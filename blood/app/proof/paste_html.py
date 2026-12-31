"""Paste web and spreadsheet examples from the original HTML conversion tests."""
from drive_cases import prove, source

examples = [
    ("code", '<pre><code class="language-ts">const a = `x`;&#10;```&#10;</code></pre>',
     "````ts\nconst a = `x`;\n```\n````"),
    ("github", '<div class="highlight highlight-source-js"><pre><span class="pl-k">const</span> x = 1;</pre></div>',
     "```js\nconst x = 1;\n```"),
    ("rust", '<pre class="language-rust"><code>fn main() {{}}</code></pre>', "```rust\nfn main() {{}}\n```"),
    ("tasks", '<ul><li><input type="checkbox" checked>Done</li><li><input type="checkbox">Todo</li></ul>',
     "- [x] Done\n- [ ] Todo"),
    ("starts", "<ol start='4'><li>Four</li><li value='8'>Eight</li></ol>", "4. Four\n8. Eight"),
    ("quote", "<blockquote><p>One</p><p>Two</p></blockquote><hr>", "> One\n>\n> Two\n\n---"),
    ("columns", '<table><tr><th>A</th><th style="text-align:RIGHT">B</th></tr><tr><td>a|b</td><td><strong>yes</strong></td></tr></table>',
     "| A | B |\n| --- | ---: |\n| a\\|b | **yes** |"),
    ("styles", '<b style="font-weight:normal"><span style="font-weight:700">Bold</span> <span style="font-style:italic;text-decoration:line-through">gone</span></b>',
     "**Bold** ~~*gone*~~"),
    ("link", '<p><a href="https://example.test/a?q=1&amp;b=2">Link</a><img src="https://example.test/a.png" alt="Image"></p>',
     "[Link](https://example.test/a?q=1&b=2)![Image](https://example.test/a.png)"),
    ("relative", '<img src="/images/a b.png">', "![](/images/a%20b.png)"),
    ("alt", '<a href="javascript:alert(1)">Safe</a><img src="data:text/html,bad" alt="Alt">', "SafeAlt"),
]
cases = [(name, ["Keep"], ["menu 51", "writing-select 0 4", "private-html "+html, "menu 72",
        source(markdown), "menu 54", source("Keep")]) for name, html, markdown in examples]
table = '<table><tr><th align="center">First</th><th align="left">Last</th></tr><tr><td>1</td><td>2</td></tr></table>'
cases.append(("aligned", ["BeforeAfter"], ["menu 51", "writing-select 6 6", "private-html "+table, "menu 72",
    source("Before\n\n| First | Last |\n| :---: | :--- |\n| 1 | 2 |\n\nAfter"), "menu 54", source("BeforeAfter")]))
prove(cases)
