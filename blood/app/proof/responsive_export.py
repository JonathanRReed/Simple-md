"""Check the actual data URLs and the paper selection without a browser."""
from pathlib import Path
import base64, os, re, struct, subprocess, sys, tempfile, zlib

assert os.environ["MAC_SLOT_HELD"]
def chunk(tag, data):
    return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))

def png(width, metadata=b""):
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",width,8,8,2,0,0,0))+
            metadata+chunk(b"IDAT",zlib.compress((b"\0"+b"\xaa\xbb\xcc"*width)*8))+chunk(b"IEND",b""))

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    folder=root/"notes"
    folder.mkdir()
    env=dict(os.environ,HOME=tmp,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
    note=folder/"note.md"
    def export(source,kind="html"):
        note.write_text(source+"\n")
        dest=root/("out."+kind)
        dest.unlink(missing_ok=True)
        subprocess.run([sys.argv[1],"--headless-render",note,dest,"--"+kind],env=env,check=True,timeout=10)
        if kind=="pdf":
            rows=subprocess.check_output(["pdfimages","-list",dest],text=True).splitlines()[2:]
            return [int(r.split()[3]) for r in rows if r.split()[2]=="image"]
        s=dest.read_text()
        assert str(root) not in s and ".png" not in s and "evil" not in s
        return s
    def images(s):
        return [base64.b64decode(t,validate=True) for t in re.findall(r"data:image/png;base64,([A-Za-z0-9+/=]+)",s)]
    for name,w in [("day",11),("day,2",22),("night",33),("night2",44)]:
        (folder/(name+".png")).write_bytes(png(w))
    note_body=('<picture><source media="(prefers-color-scheme: dark) and (min-width: 300px)" '
               'srcset="night.png 1x, night2.png 2x"><img alt="River" src="day.png" '
               'srcset="day.png 1x, day,2.png 2x"></picture>')
    s=export(note_body)
    print("embedded choices",len(images(s)),flush=True)
    assert sorted(images(s))==sorted(map(png,[11,22,33,44]))
    assert '<picture>' in s and 'prefers-color-scheme:dark) and (min-width:300px)' in s
    assert s.count(" 2x")==2 and s.count('alt="River"')==1
    assert export(note_body,"pdf")==[22]
    s=export('<img srcset="day.png 320w, day,2.png 640w" width="320" alt="River">')
    assert len(images(s))==2 and ' 320w' in s and ' 640w' in s and 'sizes="320px"' in s
    s=export('![Day](day.png#gh-light-mode-only)\n\n![Night](night.png#gh-dark-mode-only)')
    assert sorted(images(s))==sorted([png(11),png(33)]) and "@media" in s
    # A dark picture needs a dark page behind it. Paper stays light.
    dark=s.split("@media screen and (prefers-color-scheme:dark){",1)[1].split("</style>",1)[0]
    assert ".night{display:inline}" in dark and re.search(r"body\{[^}]*color-scheme:dark;background:#1[0-9a-f]{5};color:#e",dark), dark
    (root/"private.png").write_bytes(png(55))
    (folder/"alias.png").symlink_to(root/"private.png")
    (folder/"marked.png").write_bytes(png(66,chunk(b"tEXt",b"Comment\0PRIVATE")))
    s=export('<picture><source media="(evil)" srcset="night2.png"><source media="(prefers-color-scheme:dark)" '
             'srcset="alias.png 1x, %2e%2e/private.png 2x, https://evil/a 3x, marked.png 4x, night.png 1evil">'
             '<img src="day.png" onerror="evil"></picture>')
    data=images(s)
    assert len(data)==2 and png(11) in data and png(55) not in data and not any(b"PRIVATE" in x for x in data)
    print("Theme, resolution, fallback, paper, fragments and rejected sources passed.")
    same='<picture><source media="(prefers-color-scheme: dark)" srcset="day.png"><img src="day.png"></picture>'
    assert images(export(same))==[png(11)]
    assert images(export('<img src="day.png" srcset="night2.png 2x">'))==[png(44),png(11)]
