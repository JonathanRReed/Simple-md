"""Draw an exported PDF as a picture and look at the ink each piece of a page leaves, on all three systems.
Every piece stands between two words that are real text in the PDF, so its place is known without trusting the app.
A piece that is missing leaves a gap, which a check of the text alone doesn't see. No window.
Run: python3 paper_picture.py APP [NEW FOLDER for the pictures]"""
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
TAIL = "Zebrawood"
# Name, source, least width and height of the ink in points, least strokes. A row of pixels that crosses a letter
# goes dark once for each stroke, so strokes tell words in the boxes of a diagram from empty boxes.
# A formula that shows its source is one line of text, which is too low or too wide.
BLOCK = [
    ("integral", r"$$\int_0^1 x^2\,dx = \frac{1}{3}$$", 60, 25, 6),
    ("matrix", r"$$\begin{pmatrix} a & b \\ c & d \end{pmatrix}$$", 30, 20, 4),
    ("root", r"$$\sqrt{b^2 - 4ac}$$", 40, 10, 6),
    ("diagram", "```mermaid\nflowchart LR\n  Build --> Test --> Ship\n```", 120, 20, 16),
    ("picture", "![Square](square.png)", 30, 30, 1),
    ("drawing", "![Drawing](drawing.svg)", 30, 30, 1),
    ("code", "```python\nreturn people * 2\n```", 80, 7, 12),
    ("table", "| Left | Right |\n| --- | --- |\n| one | two |", 80, 30, 8),
    ("rule", "---", 200, .2, 1),
    ("quote", "> Quoted words", 50, 8, 10),
    ("label of a component", "<Weather city=\"Oslo\" />", 60, 8, 10),
    ("Chinese", "\u5065\u5eb7\u306e\u672c", 30, 10, 6),
    ("warning", "> [!WARNING]\n> Careful here", 50, 20, 10),
]
LINE = [
    ("letters", r"$h(t) = A\cos(\omega t)$", 50, 6, 8),
    ("one letter", "$x$", 3, 3, 1),
    ("rocket", "\N{ROCKET}", 5, 5, 1),
]
# What stands in the line before its last word. That word has to be as long as it is alone.
BEFORE = ["", "![a](square.png) ", "One ![a](square.png) two ![b](square.png) three ", "Speed $x^2 + y^2$ ", "So $x$ ", "Look \N{ROCKET} ", "**Bold** `code` [link](https://example.org) "]
ITEM = [("done", "- [x] taskdone", 6, 6, 2), ("open", "- [ ] taskopen", 6, 6, 1), ("bullet", "- bulleted", 1.5, 1.5, 1), ("number", "7. numbered", 3, 4, 1)]


def png(side=48):
    row = b"\0" + b"\x20\x60\xa0" * side
    def part(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">2I5B", side, side, 8, 2, 0, 0, 0)) + \
        part(b"IDAT", zlib.compress(row * side)) + part(b"IEND", b"")


def dark(page, area):
    """One row of booleans per row of pixels: what differs from the paper."""
    shot = page.get_pixmap(matrix=fitz.Matrix(SCALE, SCALE), clip=area, colorspace=fitz.csGRAY)
    return [[v < INK for v in shot.samples[y * shot.stride:y * shot.stride + shot.width]] for y in range(shot.height)]


def ink(page, area):
    """Width and height in points of the ink in the area, and the most strokes in one row."""
    rows = dark(page, area)
    ys = [y for y, row in enumerate(rows) if any(row)]
    xs = [x for x, column in enumerate(zip(*rows)) if any(column)]
    if not ys:
        return 0, 0, 0
    return (xs[-1] - xs[0] + 1) / SCALE, (ys[-1] - ys[0] + 1) / SCALE, \
        max(sum(now and not last for last, now in zip([False] + row, row)) for row in rows)


def last_word(page, area):
    """Width in points of the last word, from the right edge to the first gap as wide as a space."""
    xs = [x for x, column in enumerate(zip(*dark(page, area))) if any(column)]
    start = len(xs) - 1
    while start > 0 and xs[start] - xs[start - 1] < 2.5 * SCALE:
        start -= 1
    return (xs[-1] - xs[start] + 1) / SCALE if xs else 0


def word(pdf, text):
    found = [(page, fitz.Rect(w[:4])) for page in pdf for w in page.get_text("words") if w[4] == text]
    assert len(found) == 1, (text, len(found))
    return found[0]


def between(pdf, name):
    (page, a), (other, b) = word(pdf, "above" + name), word(pdf, "below" + name)
    if page.number == other.number:
        return [(page, fitz.Rect(0, a.y1, page.rect.x1, b.y0))]
    # Over a page break the piece stands at the foot of one page or at the head of the next.
    # Each sheet has its number in the last 36 points.
    places = [(page, fitz.Rect(0, a.y1, page.rect.x1, page.rect.y1 - 36)), (other, fitz.Rect(0, 0, other.rect.x1, b.y0))]
    return [(p, r) for p, r in places if not r.is_empty and ink(p, r)[0]] or places[:1]


def main(app, out):
    out.mkdir(parents=True)
    failed = []
    def expect(name, got, least):
        good = all(g >= l for g, l in zip(got, least))
        print("ok     " if good else "MISSING", f"{name}: {got[0]:.1f} x {got[1]:.1f} points, {got[2]} strokes, at least {least}")
        if not good:
            failed.append(name)
    (out / "square.png").write_bytes(png())
    (out / "drawing.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48"><rect x="2" y="2" width="44" height="44" fill="#206080"/></svg>')
    text = ["# Page"]
    for i, (_, source, *_) in enumerate(BLOCK):
        text += [f"aboveblock{i}", source, f"belowblock{i}"]
    for i, before in enumerate(BEFORE):
        text += [f"abovetail{i}", before + TAIL, f"belowtail{i}"]
    for i, (_, source, *_) in enumerate(LINE):
        text.append(f"before{i} {source} after{i}")
    text += [source for _, source, *_ in ITEM]
    note, path = out / "page.mdx", out / "page.pdf"
    note.write_text("\n\n".join(text) + "\n", encoding="utf-8")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(out / "profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(out))
    subprocess.run([app, "--headless-render", str(note), str(path), "--pdf"], env=env, check=True, timeout=30,
                   stdout=subprocess.DEVNULL)
    with fitz.open(path) as pdf:
        for n, page in enumerate(pdf, 1):
            page.get_pixmap(matrix=fitz.Matrix(2, 2)).save(out / f"page-{n}.png")
        for i, (name, _, *least) in enumerate(BLOCK):
            expect(name, max((ink(p, r) for p, r in between(pdf, f"block{i}")), key=lambda s: s[0] * s[1]), least)
        widths = [last_word(*between(pdf, f"tail{i}")[-1]) for i in range(len(BEFORE))]
        for before, width in zip(BEFORE, widths):
            good = width > 20 and abs(width - widths[0]) < 1.5
            print("ok     " if good else "MISSING", f"the last word after {ascii(before)}: {width:.1f} points, alone {widths[0]:.1f}")
            if not good:
                failed.append("the end of " + ascii(before))
        for i, (name, _, *least) in enumerate(LINE):
            (page, a), (_, b) = word(pdf, f"before{i}"), word(pdf, f"after{i}")
            expect(name, ink(page, fitz.Rect(a.x1 + .5, a.y0 - 2, b.x0 - .5, a.y1 + 2)), least)
        for name, source, *least in ITEM:
            page, a = word(pdf, source.split()[-1])
            expect(name, ink(page, fitz.Rect(0, a.y0, a.x0 - 1, a.y1)), least)
    assert not failed, failed
    print("Every piece of the page is on the paper")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        main(sys.argv[1], Path(sys.argv[2]).resolve())
    else:
        with tempfile.TemporaryDirectory() as folder:
            main(sys.argv[1], Path(folder).resolve() / "page")
