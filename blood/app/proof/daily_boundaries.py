"""Run the metadata fixtures through Source folding, paste, outline and Live links."""
from drive_cases import prove, source

cases = []
for size in [200,3900,4100,5000,19000,21000,60000]:
    yaml = "title: Long\nnotes: |\n"+"  *filler* [logo]: ./meta.png # not a heading\n"*((size+43)//44)
    for close in ["---", "---  \t", "---\u00a0"]:
        for bom, nl in [("", "\n"), ("\ufeff", "\r\n")]:
            header = ("---\n"+yaml+"...\n# Still metadata\n"+close+"\n").replace("\n",nl)
            body = "\n# Body *here*\n\n[logo]: ./real.png\n\nSelect this text. [Photo][logo]\n".replace("\n",nl)
            raw = header+body
            a = raw.index("Long")
            b = len(raw[:raw.index("this")].encode())
            url = "https://example.test"
            steps = ["menu 51", "menu 95", f"fold-lines 1 {header.count(chr(10))}", "menu 96",
                     f"writing-select {a} {a+4}", "private-paste "+url, "menu 12",
                     source(raw.replace("Long",url)), "menu 54", f"writing-select {b} {b+4}", "menu 12",
                     source(raw.replace("this",f"[this]({url})")), "menu 54", source(raw),
                     "menu 34", "outline-labels Body here", "menu 34", "menu 59", "live-link ./real.png Photo"]
            cases.append((f"front{len(cases)}",[bom+raw],steps))
prove(cases)
