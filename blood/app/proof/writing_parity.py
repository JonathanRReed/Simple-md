"""Run with a standalone app binary under mac-slot. «» mark selection endpoints.
Cases adapted from inline-commands, writing-commands, writing-edges and table-commands.
"""
from vim_reference import run, U, E, T
import os
import sys

BOM = "\ufeff"


def state(marked):
    left, mid, right = marked.removeprefix(BOM).replace("»", "«").split("«")
    a = len(left.encode())
    b = a + len(mid.encode())
    raw = left + mid + right
    encoded = raw.translate(str.maketrans(" \r\n\t", "␠␍␊␉"))
    return raw, f"writing-select {a} {b}", f"writing-state {a},{b},{str(marked.startswith(BOM)).lower()} {encoded}"


def exercise(before, action, after, ext="md", mode=51, omit=False):
    raw, select, start = state(before)
    result, _, finish = state(after)
    steps = [f"menu {mode}", select, start]
    if not omit:
        steps.extend([f"menu {action}"] if isinstance(action, int) else action)
    steps.append(finish)
    if raw != result:
        steps.extend([U, start, "menu 55", finish, U, start])
    return run((BOM if before.startswith(BOM) else "") + raw, steps, ext)


def inline():
    for tag, mark in [(62, "**"), (63, "*"), (144, "~~"), (145, "`")]:
        for tail in ["", "\n", "\r\n", "\r"]:
            yield "«Hello"+tail+"»", tag, mark+"«Hello»"+mark+tail
        yield "«# Title #\n\n> Quote\n\n- List»", tag, f"«# {mark}Title{mark} #\n\n> {mark}Quote{mark}\n\n- {mark}List{mark}»"
        yield "«one\r\n\r\ntwo»", tag, f"«{mark}one{mark}\r\n\r\n{mark}two{mark}»"
    for raw, expected in [("a]b",r"a\]b"), ("a[b",r"a\[b"), ("[x] y","[x] y"),
                          ("tail\\","tail\\\\"), ("code `]` ok","code `]` ok"), ("plain","plain")]:
        yield "«"+raw+"»", 64, "["+expected+"](«url»)"
    yield "«**one\ntwo**»", 62, "«one\ntwo»"
    yield "_«one\ntwo»_", 63, "«one\ntwo»"
    yield "«~~one\ntwo~~»", 144, "«one\ntwo»"
    yield "«»", 64, "[«»](url)"
    yield "[label](«url»)", 64, "«label»"
    yield BOM+"«one\r\ntwo\nlast»", 64, BOM+"[one\r\ntwo\nlast](«url»)"
    yield "Hello\r\n«»", 62, "Hello\r\n**«»**\r\n"
    yield "**«»**", 62, "«»"
    yield "a**«»**b", 62, "a«»b"
    for raw, tag, expected in [
        ("**«word»**",63,"***«word»***"), ("«**word**»",63,"*«**word**»*"),
        ("*«word»*",62,"***«word»***"), ("«*word*»",62,"**«*word*»**"),
        ("***«word»***",63,"**«word»**"), ("***«word»***",62,"*«word»*"),
        ("«***word***»",63,"«**word**»"), ("«***word***»",62,"«*word*»"),
        ("*«word»*",63,"«word»"), ("**«word»**",62,"«word»"),
        ("«*word*»",63,"«word»"), ("«**word**»",62,"«word»"),
        ("- «item»",62,"- **«item»**"), ("* «item»",63,"* *«item»*"),
        ("a ~«gone»~ b",144,"a «gone» b"), ("a _«word»_ b",63,"a «word» b"),
        ("say «hello »world",62,"say **«hello»** world"),
        ("«``a`b``»",145,"«a`b»"), ("«»",145,"`«»`"), ("`«»`",145,"«»")]:
        yield raw, tag, expected
    for body, fence in [("a`b","``"), ("`a","`` "), ("a``b`c","```"), (" both ","` ")]:
        yield "«"+body+"»", 145, fence+"«"+body+"»"+fence[::-1]
        yield "«"+body+"»", ["menu 145","menu 145"], "«"+body+"»"


def blocks():
    yield "«one ``` and ````\r\ntwo»", ["menu 66","menu 66"], "«one ``` and ````\r\ntwo»"
    yield "«one ``` and ````\r\ntwo»", 66, "`````«»\r\none ``` and ````\r\ntwo\r\n`````"
    yield "«> one\ntwo»", 66, "«> one\ntwo»"
    yield "«- item»", 66, "```«»\n- item\n```"
    yield "«»", 158, "[^1]\n\n[^1]: «»"
    yield "A\n«»", 158, "A\n[^1]\n\n[^1]: «»\n"
    yield "«Selected words».", 158, "Selected words[^1].\n\n[^1]: «»"
    yield "«> first\n> > nested»", 156, "«first\n> nested»"
    yield "  > ## «»Heading", 146, "  > «»Heading"
    yield "«»Plain prose", ["type a","menu 146",U], "«»Plain prose"
    yield BOM+"«one\r\ntwo\nthree\rfour»",154,BOM+"«1. one\r\n2. two\n3. three\r4. four»"
    yield "import the data first.\n\nexport the result.\n\n«»Some paragraph",148,"import the data first.\n\nexport the result.\n\n## «»Some paragraph"
    for nl in ["\n","\r\n","\r"]:
        for tail in ["", nl]:
            for level in range(1,7):
                yield "> «Title»"+nl+"> Other"+tail, 65 if level==1 else 146+level, "> "+"#"*level+" «Title»"+nl+"> Other"+tail
            raw = "> - [ ] one"+nl+"  2. [X] two"+nl+"ordinary [ ] prose"+tail
            yield BOM+"«"+raw+"»", 67, BOM+"«"+raw.replace("[ ] one","[x] one").replace("[X]","[ ]")+"»"
            yield "Hello«»[^2]"+nl*2+"[^2]: Existing"+tail,158,"Hello[^1][^2]"+nl*2+"[^2]: Existing"+nl*2+"[^1]: «»"+tail
        for tag, mark in [(148,"## "), (153,"- "), (155,"- [ ] "), (156,"> ")]:
            yield "«Alpha"+nl*2+"Beta"+nl+"»",tag,"«"+mark+"Alpha"+nl*2+mark+"Beta»"+nl
        for prefix in ["> ", "  ", ">   "]:
            a, b = prefix+"intro"+nl+prefix, nl+prefix+"outro"+nl
            yield a+"«code line»"+b,66,a+"```«»"+nl+prefix+"code line"+nl+prefix+"```"+b
        yield "A paragraph"+nl+"«»",157,"A paragraph"+nl*2+"---«»"+nl
        yield "A paragraph"+nl+"«»"+nl+"next",157,"A paragraph"+nl*2+"---«»"+nl*2+"next"
        yield "«»***"+nl+"next",157,"***"+nl*2+"---«»"+nl*2+"next"
        yield "9. Outside"+nl+">   «one"+nl+">   two"+nl+"»8. Outside",154,"9. Outside"+nl+"«>   1. one"+nl+">   2. two»"+nl+"8. Outside"
        for width in (5,40):
            yield "«A"+nl*2+"B»"+nl+"="*width+nl+"Body",148,"«## A"+nl*2+"## B»"+nl+"Body"
        yield "«Title»"+nl+"-----"+nl+"next"+nl,149,"### «Title»"+nl+"next"+nl
        yield "«Title"+nl+"=====»",146,"«Title»"
        yield "«Title"+nl+"====="+nl*2+"Body text"+nl+"»",148,"«## Title"+nl*2+"## Body text»"+nl
        table = nl.join(["| «Header» | Header |","| --- | --- |","|  |  |","|  |  |"])
        yield "intro"+nl+"«tail»"+nl+"after"+nl,68,"intro"+nl+"tail"+nl*2+table+nl*2+"after"+nl
        yield "intro"+nl+"«»tail"+nl+"after"+nl,68,"intro"+nl*2+table+nl*2+"tail"+nl+"after"+nl
        yield "before«»after"+nl,68,"before"+nl*2+table+nl*2+"after"+nl
        meta = BOM+"--- "+nl+"«»title: Example"+nl+"--- "+nl*2+"Body"
        yield meta,65,meta
        yield "---"+nl*2+"«»Body",65,"---"+nl*2+"# «»Body"


def tables():
    for nl in ["\n","\r\n","\r"]:
        rows = ["| H | B |","| :--- | ---: |","| one | two |","| last | x\\|y |"]
        h, d, a, b = rows
        for tail in ["",nl]:
            def join(*items):
                return nl.join(items)+tail
            raw = join(*rows)
            at = raw.replace("two","«»two")
            yield at,130,join(h,d,"|  | «» |",a,b)
            yield at,131,join(h,d,a,"|  | «» |",b)
            for pos, tag in [("two",132),("one",133)]:
                yield raw.replace(pos,"«»"+pos),tag,join("| H |  | B |","| :--- | --- | ---: |","| one | «» | two |","| last |  | x\\|y |")
            yield at,134,join(h,d,b.replace("x","«»x"))
            yield raw.replace("one","«»one"),135,join("| B |","| ---: |","| «»two |","| x\\|y |")
            yield at,136,join(a.replace("two","«»two"),d,h,b)
            yield at,137,join(h,d,b,a.replace("two","«»two"))
            yield raw.replace("H","«»H"),134,join(a.replace("one","«»one"),d,b)
            yield raw.replace("H","«»H"),130,join("| «» |  |",d,h,a,b)
            for tag, spec in enumerate([":---",":---:","---:","---"],140):
                yield at.replace("---:","-"),tag,at.replace("---:",spec)
            yield "Intro"+nl*2+join("| «»H |","| - |","| z |"),135,"Intro"+(nl*2 if tail else "")+"«»"+tail
            yield "Intro"+nl*2+join("| «»H |","| - |"),134,"Intro"+(nl*2 if tail else "")+"«»"+tail
        raw = nl.join(rows)
        for target, cmd, dest in [("H",T,"B"),("B",T,"one"),("two","key 9 2","one"),
                                  ("B",E,"two"),("one",E,"last"),(":---",T,"one"),(":---","key 9 2","B")]:
            yield raw.replace(target,"«»"+target),[cmd],raw.replace(dest,"«»"+dest)
        yield raw.replace("two","«»two"),["key 13 2"],raw.replace("two","<br>«»two")
        yield raw.replace("x","«»x"),[E],raw+nl+"|  | «» |"
        for prefix,lead in [("",""),("> ","> "),("- ","  ")]:
            small=nl.join([prefix+"A | B",lead+"--- | ---",lead+"one | two"])
            yield small.replace("one","«»one"),[T],small.replace("two","«»two")
            yield small.replace("two","«»two"),["key 9 2"],small.replace("one","«»one")
            yield small.replace("two","«»two"),[T],small+nl+lead+"| «» |  |"
        yield nl.join(["A | B","--- | ---","«»one | two","- Next | item"]),132,nl.join(["|  |A | B"," --- |--- | ---","| «» |one | two","- Next | item"])
        yield nl.join(["A | B","--- | ---","one | «»two"]),133,nl.join(["A | B|  |","--- | ---| --- ","one | two| «» |"])
        yield nl.join(["| a | b | c | d |","| - | - | - | - |","| x | `a|b` | «»y |"]),135,nl.join(["| a | b | c |","| - | - | - |","| x | `a|«»b` |"])
        yield nl.join(["> |«»a|b|","> |-|-|",r"> |x\|y|猫|"]),69,nl.join(["> | «»a    | b   |","> | ---- | --- |",r"> | x\|y | 猫  |"])


def tasks():
    for raw in ["- [ ] a\n\n1. [x] b\n\n  * [X] c\n",
                "> - [ ] quoted\n\n1) [x] ordered\n   - [ ] nested\n",
                "- [ ] first\r\n- [X] next\r- [ ] last"]:
        for i in range(len(raw)):
            if raw[i:i+3] not in ("[ ]","[x]","[X]"):
                continue
            change = "[x]" if raw[i+1]==" " else "[ ]"
            yield BOM+raw[:i]+"«»"+raw[i:],67,BOM+raw[:i]+"«»"+change+raw[i+3:]
    for prefix in ["---\n- [ ] metadata\n---\n\n```md\n- [ ] example\n```\n\n    - [ ] indented\n\n",
                   "--- \r\ntitle: x\r\n- [ ] YAML\r\n--- \r\n\r\n",
                   "$$\n- [ ] math-only\n$$\n\n> [!NOTE]\n> "]:
        yield BOM+"«"+prefix+"- [ ] actual»",67,BOM+"«"+prefix+"- [x] actual»"
    raw = '---\ntext: "- [ ] metadata"\n---\n\n```\n- [ ] code\n```\n\nimport X from "x";\n\n<Card title="- [ ] attribute">\n\n- [ ] prose\n\n</Card>'
    yield "«"+raw+"»",67,"«"+raw.replace("[ ] prose","[x] prose")+"»","mdx"
    for nl in ["\n","\r","\r\n"]:
        raw = nl.join(["---","title: x","- [ ] metadata","```","yaml","```","---","","Body","","```","code","```"])
        for tag, marked in [(67,"«"+raw+"»"),(66,raw.replace("```"+nl+"yaml"+nl+"```","«```"+nl+"yaml"+nl+"```»")),
                            (158,raw.replace("Body","«Body").replace("code","co»de"))]:
            yield marked,tag,marked


def main(groups):
    assert os.getenv("MAC_SLOT_HELD")
    failures = 0
    for group in groups:
        count = 0
        caught = False
        for case in group():
            rc, out = exercise(*case)
            count += 1
            if rc:
                print(group.__name__, count, repr(case), out[-400:], flush=True)
                failures += 1
            elif not caught and state(case[0])[0] != state(case[2])[0]:
                rc, out = exercise(*case, omit=True)
                assert rc == 1 and "FAILED writing-state" in out, out
                caught = True
        print(group.__name__, count, "omitted command caught", caught, flush=True)
        assert caught
    assert not failures, failures


if __name__ == "__main__":
    groups = [inline, blocks, tables, tasks]
    main([g for g in groups if len(sys.argv)==2 or g.__name__ in sys.argv[2:]])
