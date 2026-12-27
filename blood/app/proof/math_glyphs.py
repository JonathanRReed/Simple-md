"""Compare formula layout with a build that measures the entire math font."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def render(exe, note, target, theme):
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(target.with_suffix(".home")),
               SIMPLEMD_BLOOD_DRAW="cpu")
    subprocess.run([exe, "--headless-render", note, target, "--theme", theme,
                    "--height", "2800"], env=env, check=True, timeout=15)
    return target.read_bytes()


before, after = sys.argv[1:]
source = r"""Inline $\bar{x}$, repeated $\bar{x}$ and unsupported $\unknown{o}$.

$$
\int_{-\infty}^{\infty} e^{-x^2}\,dx = \sqrt{\pi}
$$

$$
\frac{1}{n}\sum_{i=1}^{n} x_i \qquad
A = \begin{pmatrix}1 & 2 \\ 3 & 4\end{pmatrix}
$$

$\alpha\beta\Gamma$ and $\partial f$.
"""
# Changing the height of a fraction can change the selected bracket glyph.
for depth in range(1, 9):
    fraction = r"\frac{1}{" * depth + "a" + "}" * depth
    source += "\n$$\n" + r"\left[" + fraction + r"\right]" + "\n$$\n"

with tempfile.TemporaryDirectory() as folder:
    base = Path(folder).resolve()
    note = base / "formulas.md"
    note.write_text(source)
    for theme in ["light", "dark"]:
        expected = render(before, note, base / "before.png", theme)
        actual = render(after, note, base / "after.png", theme)
        assert expected.startswith(b"\x89PNG") and expected == actual, theme
        print(theme, "formula images match")
