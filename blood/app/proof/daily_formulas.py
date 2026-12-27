"""Check the inline and display formula boundaries in daily-driver-logic."""
import os
from github_writing import article

assert os.environ["MAC_SLOT_HELD"]
for text in [r"\$x$",r"$x\$","word$x$","$x$word","$ x $"]:
    out=article(text)
    assert "math-" not in out and "x" in out,(text,out)
for text in ["$$\nx\n\ny\n$$","$$x$$\nprose","$$\nx $$ y\n$$"]:
    out=article(text)
    assert "math-display" not in out and "math-block" not in out and "x" in out,(text,out)
good=article("$$\nx^2\n$$\n")
assert "math-" in good and "x^2" in good,good
print("Formula boundaries and positive control passed")
