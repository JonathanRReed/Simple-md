"""Count painted search highlights on each side of the divider."""
from drive_cases import prove
from pathlib import Path
from PIL import Image
import tempfile


def bands(frame):
    with Image.open(frame) as png:
        image = png.convert("RGB")
    background = image.getpixel((image.width-50, image.height-50))
    # Read mixes the active orange at 12% and the other hits at 8% yellow.
    colors = [tuple((x*p+y*(100-p)+50)//100 for x,y in zip(rgb, background))
              for rgb,p in [((255,150,0),12), ((255,213,0),8)]]
    rows = []
    pixels = image.load()
    for y in range(image.height):
        # A single antialiased glyph pixel can equal the other tint.
        # A highlight fills adjacent pixels, including on the wrong side.
        found = set()
        previous = None
        for x in range(image.width):
            pixel = pixels[x,y]
            if pixel in colors and pixel == previous and x != image.width//2:
                found.add((x>=image.width//2, colors.index(pixel)))
            previous = pixel
        if found:
            assert len(found)==1, (y, found)
            if not rows or y!=rows[-1][1]+1:
                rows.append([y,y,found.pop()])
            else:
                assert rows[-1][2] in found
                rows[-1][1]=y
    return [(a*820/image.height, (b+1)*820/image.height, kind) for a,b,kind in rows]


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = "raven north\n\nA **raven**\n\nlast raven"+"\n\nWater."*100+"\n\nraven at the end"
    frames = [root/f"find{i}.png" for i in range(5)]
    actions = ["open {1}", "size 900 820", "menu 92", "menu 93", "menu 14", "type raven"]
    for i, frame in enumerate(frames):
        if i:
            actions.append("menu 15")
        actions.extend([f"right-match 4 {i%4}", f"shot {frame}"])
    prove([("split", [note, note], actions)])
    for i, frame in enumerate(frames):
        rows = bands(frame)
        if i==3:
            assert [r[2] for r in rows]==[(True, 0)], rows
            assert 48<=rows[0][0]<rows[0][1]<=820, rows
            continue
        i %= 4
        assert [r[2] for r in rows]==[(True, int(j!=i)) for j in range(3)], rows
        assert all(48<=top<bottom<=820 for top,bottom,_ in rows), rows
