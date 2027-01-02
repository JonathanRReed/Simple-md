"""Draw an exported PDF as a picture and look at the ink each piece of a page leaves, on all three systems.
Every piece stands between two words that are real text in the PDF, so its place is known without trusting the app.
A piece that is missing leaves a gap, which a check of the text alone doesn't see. No window.
Run: python3 paper_picture.py APP [FOLDER for the pictures]"""
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib
import fitz

SCALE = 4
INK = 225  # the fill behind code and table heads is lighter, a rule is darker
# name, source, least width and height of the ink in points
BLOCK = [
    ("integral", r"$$\int_0^1 x^2\,dx = \frac{1}{3}$$", 60, 20),
    ("matrix", r"$$\begin{pmatrix} a & b \\ c & d \end{pmatrix}$$", 30, 20),
    ("root", r"$$\sqrt{b^2 - 4ac}$$", 40, 10),
    ("diagram", "```mermaid\nflowchart LR\n  Build --> Test --> Ship\n```", 120, 20),
    ("picture", "![Square](square.png)", 30, 30),
    ("drawing", "![Circle](circle.svg)", 30, 30),
    ("code", "```python\nreturn people * 2\n```", 80, 7),
    ("table", "| Left | Right |\n| --- | --- |\n| one | two |", 80, 30),
    ("rule", "---", 200, .2),
    ("quote", "> Quoted words", 50, 8),
]
LINE = [
    ("letters", r"$h(t) = A\cos(\omega t)$", 50, 6),
    ("one letter", "$x$", 3, 3),
    ("emoji", "\N{ROCKET}", 5, 5),
]
ITEM = [("done", "- [x] taskdone", 6, 6), ("open", "- [ ] taskopen", 6, 6), ("bullet", "- bulleted", 1.5, 1.5), ("number", "7. numbered", 3, 4)]


def png(side=48):
    row = b"\0" + b"\x20\x60\xa0" * side
    def part(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">2I5B", side, side, 8, 2, 0, 0, 0)) + \
        part(b"IDAT", zlib.compress(row * side)) + part(b"IEND", b"")


def ink(page, area):
    """Width and height in points of what differs from the paper inside the area."""
    shot = page.get_pixmap(matrix=fitz.Matrix(SCALE, SCALE), clip=area, colorspace=fitz.csGRAY)
    dark = [(i % shot.stride, i // shot.stride) for i, v in enumerate(shot.samples) if v < INK and i % shot.stride < shot.width]
    if not dark:
        return 0, 0
    xs, ys = zip(*dark)
    return (max(xs) - min(xs) + 1) / SCALE, (max(ys) - min(ys) + 1) / SCALE


def word(pdf, text):
    found = [(page, fitz.Rect(w[:4])) for page in pdf for w in page.get_text("words") if w[4] == text]
    assert len(found) == 1, (text, len(found))
    return found[0]


def main(app, out):
    failed = []
    def expect(name, size, least):
        good = size[0] >= least[0] and size[1] >= least[1]
        print(f"{'ok     ' if good else 'MISSING'} {name}: {size[0]:.1f} x {size[1]:.1f} points, at least {least[0]} x {least[1]}")
        if not good:
            failed.append(name)
    (out / "square.png").write_bytes(png())
    (out / "circle.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48"><circle cx="24" cy="24" r="22" fill="#206080"/></svg>')
    text = ["# Page"]
    for i, (_, source, *_) in enumerate(BLOCK):
        text += [f"aboveblock{i}", source, f"belowblock{i}"]
    for i, (_, source, *_) in enumerate(LINE):
        text.append(f"before{i} {source} after{i}")
    text += [source for _, source, *_ in ITEM]
    note = out / "page.mdx"
    # The reader never runs the component. Its label has to be on the paper.
    note.write_text("\n\n".join(text + ["abovelabel", "<Weather city=\"Oslo\" />", "belowlabel"]) + "\n", encoding="utf-8")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(out / "profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(out))
    for theme in ("light", "dark"):
        path = out / f"{theme}.pdf"
        path.unlink(missing_ok=True)
        subprocess.run([app, "--headless-render", str(note), str(path), "--pdf", "--theme", theme], env=env, check=True,
                       timeout=30, stdout=subprocess.DEVNULL)
        with fitz.open(path) as pdf:
            for n, page in enumerate(pdf, 1):
                page.get_pixmap(matrix=fitz.Matrix(2, 2)).save(out / f"{theme}-{n}.png")
            def between(name, above, below, least):
                (page, a), (other, b) = word(pdf, above), word(pdf, below)
                # Over a page break the piece stands at the foot of one page or at the head of the next.
                places = [(page, fitz.Rect(0, a.y1, page.rect.x1, b.y0))] if page.number == other.number else \
                    [(page, fitz.Rect(0, a.y1, page.rect.x1, page.rect.y1 - 36)), (other, fitz.Rect(0, 0, other.rect.x1, b.y0))]
                sizes = [ink(p, r) for p, r in places if not r.is_empty]
                expect(f"{theme} {name}", max(sizes, key=lambda s: s[0] * s[1]), least)
            for i, (name, _, *least) in enumerate(BLOCK):
                between(name, f"aboveblock{i}", f"belowblock{i}", least)
            between("label of a component", "abovelabel", "belowlabel", (60, 8))
            for i, (name, _, *least) in enumerate(LINE):
                (page, a), (_, b) = word(pdf, f"before{i}"), word(pdf, f"after{i}")
                expect(f"{theme} {name}", ink(page, fitz.Rect(a.x1 + .5, a.y0 - 2, b.x0 - .5, a.y1 + 2)), least)
            for name, source, *least in ITEM:
                page, a = word(pdf, source.split()[-1])
                expect(f"{theme} {name}", ink(page, fitz.Rect(0, a.y0, a.x0 - 1, a.y1)), least)
    assert not failed, failed
    print("Every piece of the page is on the paper, in both themes")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        target = Path(sys.argv[2]).resolve()
        target.mkdir(parents=True, exist_ok=True)
        main(sys.argv[1], target)
    else:
        with tempfile.TemporaryDirectory() as folder:
            main(sys.argv[1], Path(folder).resolve())
