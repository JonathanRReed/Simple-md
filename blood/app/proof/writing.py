"""Run the real editor against generated documents, comparing bytes after each edit and undo."""
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
rng = random.Random(931041)


def check(value):
    return "source-bytes " + value.replace("\r", "␍").replace("\n", "␊").replace(" ", "␠")


def run(raw, steps):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve() / "session-proof"
        folder.mkdir()
        note = folder / "note.md"
        note.write_bytes(raw.encode())
        script = folder / "steps"
        script.write_text("\n".join([f"open {note}", *steps, "menu 52", "menu 7", "quit?"]))
        subprocess.run([exe, "--headless-drive", script],
                       env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(folder / "home"),
                                SIMPLEMD_BLOOD_EDIT_ONLY=str(folder)), check=True, timeout=15)
        assert note.read_bytes() == raw.encode()


def tables(mode, nl, tail, word):
    rows = [["A", "B"], [":---", "---:"], [word, "猫"], ["g", "h"]]

    def table(data):
        return nl.join("|" + "|".join(row) + "|" for row in data) + tail

    raw = table(rows)
    steps = [f"menu {mode}"]
    top = "key 63232 1"
    tab, enter = "key 9 0", "key 13 0"

    def edit(keys, expected):
        steps.extend([top, *keys, check(expected), "menu 54", check(raw)])

    for command in range(130, 144):
        changed = [row[:] for row in rows]
        if command == 130:
            changed.insert(2, changed[0])
            changed[0] = ["  ", "  "]
        elif command == 131:
            changed.insert(2, ["  ", "  "])
        elif command in (132, 133):
            for i, row in enumerate(changed):
                row.insert(command - 132, " --- " if i == 1 else "  ")
        elif command == 134:
            changed[0] = changed.pop(2)
        elif command == 135:
            for row in changed:
                row.pop(0)
        elif command in (136, 137):
            changed[0], changed[2] = changed[2], changed[0]
        elif command in (138, 139):
            for row in changed:
                row.reverse()
        else:
            changed[1][0] = [":---", ":---:", "---:", "---"][command - 140]
        if command == 140:
            changed[1][0], changed[1][1] = ":---", ":---"
        before = {136: [enter], 138: [tab], 140: [tab]}.get(command, [])
        edit([*before, f"menu {command}"], table(changed))
    edit([tab, enter, "type X"], raw.replace("猫", "X猫"))
    edit([tab, enter, "key 9 2", "type X"], raw.replace(word, "X" + word))
    edit([tab, "key 13 2"], raw.replace("B", "<br>B"))
    for keys in ([tab, enter, enter, tab], [tab, enter, enter, enter]):
        edit(keys, table(rows + [["  ", "  "]]))
    if mode == 59:
        edit(["at h", "click", "key 9 2", "type X"], raw.replace("|g|", "|Xg|"))
    run(raw, steps)


def edges(mode):
    def edit(raw, keys, expected):
        run(raw, [f"menu {mode}", *keys, check(expected), "menu 54", check(raw)])

    tab, back, enter = "key 9 0", "key 9 2", "key 13 0"
    for nl in ("\n", "\r\n", "\r"):
        raw = nl.join(["a|b", "-|-", "x|y"])
        edit(raw, [tab, enter, "type X"], raw[:-1]+"Xy")
        edit(raw, [tab, enter, tab], raw+nl+"|  |  |")
        edit(raw, [tab, back, "type X"], "X"+raw)
        edit(raw, ["menu 132"], nl.join(["|  |a|b"," --- |-|-","|  |x|y"]))
        edit(raw, ["menu 133"], nl.join(["a|  |b","-| --- |-","x|  |y"]))
        edit(raw, ["menu 135"], nl.join(["|b|","|-|","|y|"]))
        edit(raw, ["key 63233 1", "menu 134"], nl.join(["a|b","-|-"]))
        quoted = nl.join(["> |a|b|","> |-|-|",r"> |x\|y|猫|","- outside | alone"])
        to_b = ["key 63235 0"]*3 + [tab]
        edit(quoted, [*to_b,enter,tab], quoted.replace("- outside","> |  |  |"+nl+"- outside"))
        edit(quoted, [*to_b,"menu 69"], nl.join(["> | a    | b   |","> | ---- | --- |",r"> | x\|y | 猫  |","- outside | alone"]))
        code = nl.join(["|a|b|","|:-|-:|",r"|`a\|b`|👩‍🚀|"])
        edit(code, ["menu 69"], nl.join(["| a      | b    |","| :----- | ---: |",r"| `a\|b` | 👩‍🚀   |"]))
        edit("one"+nl+"two", ["key 63235 0"]*3+["menu 68"], nl.join(["one","","| Header | Header |","| --- | --- |","|  |  |","|  |  |","","","two"]))


def writing(mode):
    def edit(raw, keys, expected, toggle=False):
        steps = [f"menu {mode}", *keys, check(expected)]
        if toggle:
            steps.extend([keys[-1],check(raw),"menu 54",check(expected)])
        run(raw, [*steps, "menu 54", check(raw)])

    for nl in ("\n","\r\n","\r"):
        word = rng.choice(["👩‍🚀","猫","אב","é"]) + str(rng.randrange(99))
        raw = word+nl+"end"
        for tag, mark in [(62,"**"), (63,"*"), (144,"~~"), (145,"`")]:
            edit(word, ["menu 13",f"menu {tag}"], mark+word+mark, True)
            edit(raw, ["menu 13",f"menu {tag}"], mark+word+mark+nl+mark+"end"+mark, True)
        for tag, mark in [(65,"# "), (153,"- "), (155,"- [ ] "), (156,"> ")] + [(146+i,"#"*i+" ") for i in range(2,7)]:
            edit(raw, ["menu 13",f"menu {tag}"], mark+word+nl+mark+"end", True)
        edit(raw, ["menu 13","menu 154"], "1. "+word+nl+"2. end", True)
        edit("`a`b", ["menu 13","menu 145"], "`` `a`b ``", True)
        edit(raw, ["menu 13","menu 66"], "```"+nl+raw+nl+"```", True)
        edit("## "+raw, ["menu 146"],raw)
        edit(raw, ["menu 157"], word+nl+nl+"---"+nl+nl+"end")
        edit(word, ["menu 13","menu 158"], word+"[^1]"+"\n\n"+"[^1]: ")
        edit(raw, ["menu 160"],"end"+nl+word)
        edit(raw, ["key 63233 1","menu 159"],"end"+nl+word)
        edit(raw, ["menu 161"], word+nl+raw)
        edit(word, ["menu 13","menu 64"],"["+word+"](url)", True)
        edit("- [ ] "+word+nl+"- [x] end", ["menu 13","menu 67"],"- [x] "+word+nl+"- [ ] end", True)


def selections():
    for word in ("x", "猫", "👩‍🚀"):
        raw = word+" / "+word+"\r\n"+word
        select = ["menu 51","key 63235 2"]
        for tag, mark in [(62,"**"),(63,"*"),(144,"~~"),(145,"`")]:
            changed = raw.replace(word,mark+word+mark)
            run(raw,[*select,"menu 164",f"menu {tag}",check(changed),f"menu {tag}",check(raw),
                     "menu 54",check(changed),"menu 54",check(raw)])
        run(raw,[*select,"menu 163","type Z",check("Z / Z\r\n"+word),"menu 54",check(raw)])
        run(raw,[*select,"menu 164","type *",check(raw.replace(word,"*"+word+"*")),"menu 54",check(raw)])
    run("cat\ndog",["menu 51","key 63235 2","menu 165","type Z",check("Zat\nZog"),"menu 54",check("cat\ndog")])


def paste():
    raw = "title\r\n\r\nend"
    url = "https://example.com/a)"
    for tag, wanted in [(12,"[title](<"+url+">)"), (162,url)]:
        run(raw, ["menu 51","private-paste "+url,*["key 63235 2"]*5,f"menu {tag}",
                  check(wanted+raw[5:]),"menu 54",check(raw)])
    raw = "aabb\r\nend"
    table = "| A | B |\r\n| --- | --- |\r\n| 猫 |  |"
    run(raw, ["menu 51","key 63235 0","key 63235 0","private-paste A␉B␊猫␉","menu 72",
              check("aa\r\n\r\n"+table+"\r\n\r\nbb\r\nend"),"menu 54",check(raw)])


def source():
    raw = "1. first\r\n2. next\n3. end\n8. restart"
    run(raw, ["menu 51", *["key 63235 0"]*8, "key 13 0",
              check("1. first\n2. \r\n3. next\n4. end\n8. restart"),"menu 54",check(raw)])
    raw = "# Test title\n\n[see](#te"
    run(raw, ["menu 51", "key 63233 1", "menu 166",check(raw+"st-title)"),"menu 54",check(raw)])
    for raw in ["```\nx\n```", "---\ntitle: t\n---\n\nbody"]:
        run(raw,["menu 51","key 63233 0","menu 95","folded 1","menu 96","folded 0",check(raw)])


def table_stops():
    for mode in (51, 59):
        for nl in ("\n","\r\n","\r"):
            raw = nl.join(["|a|b|", "|-|-|", "|1|2|"])
            base = [f"menu {mode}", *["key 63235 0"]*6]
            for key, target in [("key 9 0","1"), ("key 9 2","b"), ("key 13 0","1")]:
                run(raw, [*base, key, "type X", check(raw.replace(target,"X"+target)), "menu 54", check(raw)])
            for tag, expected in [(132,"| X |a|b|"), (133,"|a| X |b|")]:
                tail = ["| --- |-|-|","|  |1|2|"] if tag==132 else ["|-| --- |-|","|1|  |2|"]
                run(raw, [f"menu {mode}", f"menu {tag}", "type X", check(nl.join([expected,*tail])),
                          "menu 54","menu 54",check(raw)])
            run(raw, [f"menu {mode}","key 9 0","key 13 0","menu 134","type X",check(nl.join(["|a|Xb|","|-|-|"])),
                      "menu 54","menu 54",check(raw)])
            raw = "intro"+nl+nl+nl.join(["|a|","|-|","|z|"])
            run(raw, [f"menu {mode}","key 63233 1","menu 135",check("intro"),"menu 54",check(raw)])
            raw = "intro"+nl+nl+nl.join(["|a|","|-|"])
            # End is on the divider, where Delete Row must leave the header intact.
            run(raw, [f"menu {mode}","key 63233 1","menu 134",check(raw),
                      "key 63232 1",*["key 63235 0"]*8,"menu 134",check("intro"),"menu 54",check(raw)])


def references():
    for nl in ("\n","\r\n","\r"):
        raw = "[^1]: old"+nl+nl+"word"
        run(raw, ["menu 51","key 63233 1","menu 158",check(raw+"[^2]"+nl+nl+"[^2]: "),"menu 54",check(raw)])
        raw = "word"+nl+"[^1]: old"+nl
        run(raw, ["menu 51",*["key 63235 2"]*4, "menu 158",
                  check("word[^2]"+raw[4:]+nl+"[^2]: "+nl),"menu 54",check(raw)])
        for tail in ("",nl):
            base="intro"+nl+nl
            for tag,rows in [(134,["|a|","|-|"]),(135,["|a|","|-|","|z|"])]:
                raw = base+nl.join(rows)+tail
                run(raw, ["menu 51",*["key 63235 0"]*8,f"menu {tag}",check("intro" if tail=="" else base+tail),
                          "menu 54",check(raw)])


def mixed_blocks():
    for mode in (51,59):
        raw = "# Header\r\n> quote\n\n- [ ] task"
        for tag,mark in [(62,"**"),(63,"*"),(144,"~~"),(145,"`")]:
            expected = raw
            for word in ("Header","quote","task"):
                expected = expected.replace(word,mark+word+mark)
            run(raw,[f"menu {mode}","menu 13",f"menu {tag}",check(expected),
                     f"menu {tag}",check(raw),"menu 54",check(expected),"menu 54",check(raw)])
        raw = "intro\r\n\r\n```\r\n- [ ] code\r\n```\r\n\r\n- [ ] prose"
        run(raw,[f"menu {mode}","menu 13","menu 67",check(raw.replace("[ ] prose","[x] prose")),
                 "menu 54",check(raw)])


def ragged():
    for mode in (51,59):
        for lead,indent in (("",""),("> ","> "),("- ","  "),("> - ",">   ")):
            raw=lead+"a|b\r\n"+indent+"-|-\r\n"+indent+"one\r\n"+indent+"x|y|extra"
            keys=[f"menu {mode}",*["key 63235 0"]*len(lead)]
            run(raw,[*keys,"key 13 0","type Z",check(raw.replace("one","Zone")),"menu 54",check(raw)])
            run(raw,[*keys,"key 9 0","key 13 0","type X",check(raw.replace("one","one| X |")),
                     "menu 54","menu 54",check(raw)])
            run(raw,[*keys,"menu 69",check(lead+"| a   | b   |       |\r\n"+indent+"| --- | --- | ----- |\r\n"+
                       indent+"| one |     |       |\r\n"+indent+"| x   | y   | extra |"),"menu 54",check(raw)])


def round_trips():
    raw="x x x"
    run(raw,["menu 51","key 63235 2","menu 164","type Z",check("Z Z Z"),
             "menu 54",check(raw),"type q",check("q q q"),"menu 54",check(raw),
             "menu 55","type r",check("qr qr qr"),"menu 54","menu 54",check(raw)])
    for mode in (51,59):
        for raw,tag,expected in [("# One\n## Two",148,"## One\nTwo"),
                                 ("~~abc~~",144,"abc"),
                                 ("**one** and **two**",62,"**one** **and** **two**")]:
            run(raw,[f"menu {mode}","menu 13",f"menu {tag}",check(expected),f"menu {tag}",check(raw),
                     "menu 54",check(expected),"menu 54",check(raw)])
        for i in range(12):
            word=rng.choice(["猫","👩‍🚀","العربية","hello","é"])+str(rng.randrange(9900))
            raw = "# **"+word+"** and *two*\r\n\n> ~~three~~\n- four"
            steps=[f"menu {mode}"]
            for tag in (62,63,144,145,65,148,153,154,155,156):
                steps.extend(["menu 13",f"menu {tag}",f"menu {tag}",check(raw),"menu 54","menu 54",check(raw)])
            run(raw,steps)


def side():
    raw = "\n\n".join(f"## Chapter {i}\n\nParagraph {i}. " + "long text "*20 for i in range(75))
    for ratio,target in [(1,20),(38,38),(95,80)]:
        run(raw,["menu 84",f"drag-divider {ratio}",f"divider {target}","to 830 310","scroll -710","linked",
                 "to 45 200","scroll -300","linked","menu 51","menu 84",f"divider {target}",check(raw)])


def completion():
    for prefix, suffix, definition in [
        ("[see][gi", "thub]", "[github]: https://example.test"),
        ("Use [^my", "note]", "[^mynote]: text"),
    ]:
        raw = definition+"\n\n"+prefix
        run(raw,["menu 51","key 63233 1","menu 166",check(raw+suffix),"menu 54",check(raw)])
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()/"session-proof"
        folder.mkdir()
        note = folder/"note.md"
        peer = folder/"peer.md"
        peer.write_text("# Other chapter")
        raw="[see](peer.md#oth"
        note.write_text(raw)
        steps = folder/"steps"
        steps.write_text("\n".join([f"open {peer}","menu 51",f"open {note}","menu 51","key 63233 1","menu 166",
                                    check(raw+"er-chapter)"),"menu 54",check(raw),"menu 7","quit?"]))
        subprocess.run([exe,"--headless-drive",steps],check=True,timeout=12,
                       env=dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/home",SIMPLEMD_BLOOD_EDIT_ONLY=str(folder)))


def live_objects():
    samples = [
        ("Hello **bold** text", "bold"),
        ("```js\nconst count = 1\n```", "count"),
        ("Formula $x+1$ end", "x"),
        ("![alt](absent.png)", "alt"),
        ("<details>\n<summary>More</summary>\n\nBody\n\n</details>", "More"),
        ("```mermaid\nflowchart LR\nA --> B\n```", "A"),
    ]
    for raw,target in samples:
        index=raw.index(target)
        run(raw,["menu 59",*["key 63235 0"]*index,"type X",check(raw[:index]+"X"+raw[index:]),
                 "menu 54",check(raw),"key 63233 1","menu 51",check(raw)])


def live_clicks():
    for before,title,after in [("", "turtle", ""), ("```js\nconst ", "turtle", " = 1\n```"), ("| heading | next |\n| --- | --- |\n| ", "turtle", " | abc |"), ("<details open>\n<summary>","turtle","</summary>\n\nwords\n\n</details>"), ("[","turtle","](near.md)")]:
        raw="# Intro\n\n"+before+title+after+"\n\nlast"
        lines=raw.split("\n")
        idx=next(i for i,line in enumerate(lines) if title in line)
        expected="\n".join(lines[:idx]+[lines[idx]]+lines[idx:])
        run(raw,["menu 59","at "+title,"click","menu 161",check(expected),"menu 54",check(raw)])


def tall_blocks():
    import struct
    import zlib
    def chunk(name, b):
        return struct.pack(">I",len(b))+name+b+struct.pack(">I",zlib.crc32(name+b))
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp).resolve()/"session-proof"
        d.mkdir()
        png=(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",64,1200,8,2,0,0,0))
             +chunk(b"IDAT",zlib.compress((b"\0"+b"\x11\x22\x88"*64)*1200))+chunk(b"IEND",b""))
        (d/"tall.png").write_bytes(png)
        raw=("# Top\n\n![tall](tall.png)\n\n## Flow\n\n```mermaid\nflowchart TD\n"+
             "\n".join(f"A{i} --> A{i+1}" for i in range(16))+"\n```\n\n"+
             "\n\n".join(f"Paragraph {i}" for i in range(80)))
        note=d/"note.md"
        note.write_text(raw)
        steps=d/"steps"
        steps.write_text("\n".join([f"open {note}","menu 84","to 800 300","scroll -510","linked",
                        "scroll -910","linked","to 30 300","scroll -580","linked",check(raw),"menu 7","quit?"]))
        subprocess.run([exe,"--headless-drive",steps],env=dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/home",
                       SIMPLEMD_BLOOD_EDIT_ONLY=str(d)),check=True,timeout=15)
        assert note.read_bytes()==raw.encode()


if __name__ == "__main__":
    tall_blocks()
    live_clicks()
    live_objects()
    completion()
    side()
    round_trips()
    ragged()
    mixed_blocks()
    references()
    table_stops()
    source()
    paste()
    selections()
    for mode in (51, 59):
        writing(mode)
        edges(mode)
        for nl in ("\n", "\r\n", "\r"):
            for tail in ("", nl):
                word = rng.choice(["אב", "👩‍🚀", "é", r"x\|y", r"`a\|b`"]) + str(rng.randrange(100000))
                tables(mode, nl, tail, word)
    print("Source and Live writing passed")
