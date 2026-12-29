"""Compare static MDX labels and the order of plain and backtick math."""
import os
import re
from time import monotonic
from github_writing import article

assert os.environ["MAC_SLOT_HELD"]
notice = article("Text <Notice>Bring a hat</Notice>.", "mdx")
assert re.sub("<[^>]+>", "", notice) == "Text Notice Bring a hat.", notice
details = article('<details className="fake" open>\n\n<summary>Title</summary>\n\n'
                  '**child** <a href="javascript:run()" onClick={run()}>link</a>\n\n</details>', "mdx")
assert "<p>Title</p><p><strong>child</strong> link</p>" in details, details
assert not any(token in details for token in ["fake", "className", "onClick", "run()", "javascript:"])
author=article('See <a href="https://example.invalid/guide" className="ignored" onClick={run()}>guide</a> and <a href={target}>dynamic</a>.',"mdx")
assert '<a rel="noreferrer" href="https://example.invalid/guide">guide</a>' in author,author
assert author.count("<a ")==1 and "dynamic" in author and not any(x in author for x in ["className","ignored","run()","target"]),author
assert article(r'$`\sqrt{\$4}`$') == (
    '<p><math xmlns="http://www.w3.org/1998/Math/MathML" display="inline">'
    '<semantics><mrow><msqrt><mrow><mi mathvariant="normal">$</mi><mn>4</mn></mrow></msqrt></mrow>'
    r'<annotation encoding="application/x-tex">\sqrt{\$4}</annotation></semantics></math>'
    r'<code class="math-inline">\sqrt{\$4}</code></p>')


def scan(count):
    start = monotonic()
    html = article('$x$ $`y`$ '*count)
    elapsed = monotonic()-start
    assert re.findall(r'<code class="math-inline">(.*?)</code>', html) == ["x", "y"]*count
    return elapsed


# Include launch, layout and export. This measures the whole command.
small, large = (min(scan(n) for _ in range(3)) for n in (1600, 6400))
assert large < max(0.080, small*6), (small, large)
print("Static labels and math passed. Fastest exports in seconds", small, large)
