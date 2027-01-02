"""Keep Hebrew text on its original right edge across an inline code wrap."""
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for prefix in ("","- ","> ","<center>"):
        text=prefix+"ההנחיות נמצאות בתוך הקובץ `tests fixtures` ואחר כך ממשיכים בקריאה עד כאן."
        if prefix=="<center>": text=text.replace("`tests fixtures`","<code>tests fixtures</code>")+"</center>"
        note=root/"example.md"
        note.write_text(text)
        image=root/"line.png"
        subprocess.run([sys.argv[1],"--headless-render",note,image,"--width","324","--height","330"],check=True,capture_output=True)
        gray=Image.open(image).convert("L")
        ends=[]
        for y in range(gray.height):
            pixels=[x for x in range(gray.width) if gray.getpixel((x,y))<100]
            right=max(pixels,default=-1)
            if right<0: continue
            if not ends or y-ends[-1][0]>9: ends.append([y,right,pixels[0]])
            else: ends[-1]=[y,max(ends[-1][1],right),min(ends[-1][2],pixels[0])]
        print(prefix,gray.size,ends,flush=True)
        assert len(ends)>=3
        if prefix=="<center>":
            assert all(abs(left+right-gray.width)<40 for _,right,left in ends)
        else:
            assert max(x for _,x,_ in ends)-min(x for _,x,_ in ends)<32
