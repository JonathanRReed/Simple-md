"""Run with an absolute binary, as for writing.py."""
from writing import run, check, exe
from pathlib import Path
import tempfile, struct, zlib, subprocess, os


def image_body():
    def chunk(kind,data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp).resolve()/"session-proof"
        folder.mkdir()
        png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",240,130,8,2,0,0,0))
        png+=chunk(b"IDAT",zlib.compress((b"\0"+b"\x18\x3f\xb5"*240)*130))+chunk(b"IEND",b"")
        (folder/"image.png").write_bytes(png)
        raw="# Intro\n\nSee ![cat](image.png) now.\n\nEnd"
        offset=raw.index("!")
        note=folder/"photo.md"
        note.write_text(raw)
        steps=folder/"steps"
        steps.write_text("\n".join([f"open {note}","menu 59","inside-image","click",
            f"carets {offset},{offset}","type X",check(raw.replace("!", "X!")),"menu 54",check(raw),"menu 7","quit?"]))
        subprocess.run([exe,"--headless-drive",steps],env=dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/home",
                       SIMPLEMD_BLOOD_EDIT_ONLY=str(folder)),check=True,timeout=15)


def cursors(n):
    row="abXc d"
    raw="\n".join([row]*n)
    right="key 63235 0"
    choose=["menu 51",right,right,"key 63235 2","menu 164"]
    def carets(a,b):
        return "carets "+" ".join(f"{i*7+a},{i*7+b}" for i in range(n))
    def edit(keys,want):
        run(raw,[*choose,carets(2,3),*keys,check(want),"menu 54",check(raw),carets(2,3),"menu 55",check(want),
                 "menu 54",check(raw)])
    def rows(text):return "\n".join([text]*n)
    for key,result in [("type Y","abYc d"),("key 127 0","abc d"),("key 63272 0","abc d"),
                       ("key 13 0","ab\nc d"),("key 32 0","ab c d"),("key 9 0","ab\tc d"),
                       ("menu 62","ab**X**c d"),("menu 63","ab*X*c d"),("menu 64","ab[X](url)c d"),
                       ("menu 144","ab~~X~~c d"),("menu 145","ab`X`c d")]:
        edit([key],rows(result))
    for key,place in [("key 63234 0",2),(right,3),("key 63273 0",0),("key 63275 0",6),
                       ("key 63234 1",0),("key 63235 1",6)]:
        run(raw,[*choose,key,carets(place,place),"type Y",check(rows(row[:place]+"Y"+row[place:])),
                 "menu 54",check(raw),carets(place,place)])
    for key,result in [("key 63234 0","abYZc d"),("key 63235 0","abZcY d")]:
        run(raw,[*choose,"type Z",key,"type Y",check(rows(result)),
                 "menu 54","menu 54",check(raw)])
    for tag in (12,72,162):
        edit(["private-paste *",f"menu {tag}"],rows("ab*c d"))
    for tag in (10,11,57):
        run(raw,[*choose,f"menu {tag}",check(rows("abc d") if tag==57 else raw),"menu 13","menu 162",
                 check(rows("X")),"menu 54",*(["menu 54"] if tag==57 else []),check(raw)])
    for key in ("key 127 0","key 63272 0"):
        run(raw,[*choose,"type Z",key,check(rows("abc d" if key=="key 127 0" else "abZ d")),
                 "menu 54",check(rows("abZc d")),"menu 54",check(raw)])


    # Move together on logical rows, including rows outside the viewport.
    for key,first,last in [(63232,0,max(1,n-1)),(63233,min(1,n-1),n)]:
        stops="carets "+" ".join(f"{7*i+3},{7*i+3}" for i in range(first,last))
        run(raw,[*choose,f"key {key} 0",stops,check(raw)])
    for key,at in [(63232,0),(63233,len(raw))]:
        run(raw,[*choose,f"key {key} 1",f"carets {at},{at}",check(raw)])
    for key,location in [(63235,4),(63234,2)]:
        run(raw,[*choose,f"key {key} 2",carets(2,location),check(raw)])
    for key,place in [(63234,0),(63235,4),(63232,0),(63233,6)]:
        run(raw,[*choose,f"key {key} 4",carets(place,place),check(raw)])
    # Dragging starts a new ordinary selection, without changing the old ranges.
    run(raw,[*choose,"source-drag 0 2","carets 0,2",check(raw),"type Y",check("Y"+raw[2:]),
             "menu 54",check(raw),"carets 0,2"])
    for key in ("key 63276 0","key 63277 0"):
        run(raw,[*choose,key,check(raw)])
    # Replacing distinct clipboard rows must keep the destinations in order.
    pieces=[str(i) for i in range(n)]
    edit(["private-paste "+"␊".join(pieces),"menu 162"],"\n".join("ab"+p+"c d" for p in pieces))
    for tag in (10,57):
        original="cat\ndog"
        run(original,["menu 51","key 63235 2","menu 165",f"menu {tag}","menu 13","menu 162",check("c\nd"),
                      "menu 54",*(["menu 54"] if tag==57 else []),check(original)])


if __name__=="__main__":
    image_body()
    for n in (1,2,200):cursors(n)
    print("Image body and cursor checks passed")
