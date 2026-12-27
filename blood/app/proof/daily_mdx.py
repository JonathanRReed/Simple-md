"""Check static Markdown children, escaped expressions and surrounding prose."""
import os
import re
from github_writing import article

assert os.environ["MAC_SLOT_HELD"]
hidden = article('import {\n A\n} from "x"\n\n# Heading\n\n{/* private */}\n\n```mdx\n<A />\n{value}\n```', "mdx")
assert "private" not in hidden and 'from "x"' not in hidden, hidden
assert 'Heading</h1>' in hidden and '&lt;A /&gt;' in hidden and '{value}' in hidden, hidden
nested = article('Text <Badge>**bold** {"<img onerror=run()>"}</Badge>.\n\n'
                 '<Card title={run()}>\n\n## Child\n\n<Nested />\n\n</Card>', "mdx")
for part in ["Badge", "<strong><kbd>bold</kbd></strong>", "Nested", "Child</h2>", "&lt;img onerror=run()&gt;"]:
    assert part in nested, nested
assert "<img onerror" not in nested and "run()</" not in nested, nested
wrapped = article('Before <Badge\n value={1}>**inside**</Badge> after {\n 2 + 2\n} tail.\n\n# Next', "mdx")
assert wrapped.count("<p>") == 1 and "Next</h1>" in wrapped, wrapped
assert re.search(r"<p>Before .*<strong>(?:<kbd>)?inside(?:</kbd>)?</strong>.* after .* tail\.</p>", wrapped, re.S), wrapped
print("Static MDX paragraphs, labels and expressions passed")
