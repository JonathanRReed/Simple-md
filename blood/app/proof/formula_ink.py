"""Reject source fallbacks and check the pixels of each formula separately."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from PIL import Image, ImageChops

exe = Path(sys.argv[1]).resolve()
cases = [
    r"$x_i^2$",
    r"\frac{a}{b}",
    r"\begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix}",
    r"\sqrt{x+1}",
    r"\sum_{i=1}^n i",
    r"\widehat{ABCDE}",
    r"\mathreflectbox{<}",
]


def display(source):
    return "$$\n" + source + "\n$$"


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note, steps = root/"Formulas.md", root/"steps"
    profile = root
    if os.getenv("SIMPLEMD_WINE_CLI"):
        profile = Path(subprocess.check_output(["winepath", "-w", root], text=True).strip().replace("\\", "/"))
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile/"home"),
               SIMPLEMD_BLOOD_EDIT_ONLY=str(profile), SIMPLEMD_BLOOD_DRAW="cpu")

    def run(*args):
        subprocess.run([exe, *args], env=env, check=True, timeout=20)

    def render(source, name, height, scroll=0):
        note.write_bytes(source.encode())
        png = root/(name+".png")
        run("--headless-render", note, png, "--width", "760", "--height", str(height),
            "--theme", "light", "--scroll", str(scroll))
        return png

    blocks = [cases[0]] + [display(s) for s in cases[1:]]
    picture = render("\n\n".join(blocks), "formulas", 960)
    if sys.platform == "win32":
        logs = Path("build/windows-proofs")
        logs.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(picture, logs/picture.name)
    # A failed formula has a Copy Source button, which math-painted rejects.
    steps.write_bytes(f"open {note}\nsize 760 960\nmath-painted 1 6\n".encode())
    run("--headless-drive", steps)

    for i, block in enumerate(blocks):
        with Image.open(render(block, str(i), 240)) as image:
            page = image.convert("RGB")
        paper = Image.new("RGB", page.size, page.getpixel((0, 0)))
        ink = ImageChops.difference(page, paper).convert("L").point(lambda v: 255 if v > 64 else 0)
        assert ink.getbbox(), block
        if "reflectbox" in block:
            # The point of the reflected less-than sign belongs on the right.
            mark = ink.crop(ink.getbbox())
            middle = mark.crop((0, mark.height//3, mark.width, 2*mark.height//3)).getbbox()
            assert middle and middle[0]+middle[2] > mark.width, (block, mark.size, middle)

    # Half black over the light page. The Mac CPU painter blends in linear light.
    with Image.open(render(display(r"\textcolor{#00000080}{M}"), "alpha", 240)) as image:
        gray = image.convert("L")
        contrast = gray.getpixel((0, 0)) - gray.getextrema()[0]
        expected = 66 if sys.platform == "darwin" else 123
        assert abs(contrast - expected) < 20, contrast

    tall = display(r"\begin{matrix}" + r" \\ ".join(["M"]*32) + r"\end{matrix}")
    for scroll in (0, 2000):
        with Image.open(render(tall, f"matrix-{scroll}", 240, scroll)) as image:
            middle = image.crop((image.width//3, 0, 2*image.width//3, image.height))
            assert middle.convert("L").getextrema()[0] < 128, scroll
print("Inline and display formulas have ink. The reflected sign points right.")
