"""Check main document bytes and selection after seeded editor-text edits and history."""
from drive_cases import prove
from writing_parity import state
import re


def ending(raw):
    pairs = raw.count("\r\n")
    lf, cr = raw.count("\n")-pairs, raw.count("\r")-pairs
    return "\r\n" if pairs>max(lf,cr) else "\r" if cr>max(lf,pairs) else "\n"


def cases(mode, original):
    seed = 91

    def pick(n):
        nonlocal seed
        seed = (seed*1664525+1013904223) & 0xffffffff
        return seed % n

    bom = original[:1] if original.startswith("\ufeff") else ""
    raw = original[len(bom):]
    for batch in range(12):
        initial = bom+raw
        actions = [f"menu {mode}"]
        for i in range(50):
            # Pick complete scalar and newline boundaries, never half of a CRLF or emoji.
            stops = [0]+[m.end() for m in re.finditer(r"\r\n|.",raw,re.S)]
            start = pick(len(stops))
            a = stops[start]
            b = stops[min(len(stops)-1,start+pick(5))]
            paste = ["x", "\n", "😀", "a\nb\nc", ""][pick(5)]
            if not paste and a==b:
                continue
            before = state(bom+raw[:a]+"«"+raw[a:b]+"»"+raw[b:])
            inserted = paste.replace("\n",ending(initial))
            if inserted==raw[a:b]:
                continue
            left = raw[:a]+inserted
            after = state(bom+left+"«»"+raw[b:])
            actions += [before[1], before[2]]
            if paste:
                actions += ["private-paste "+paste.replace("\n","␊"), "menu 162"]
            else:
                actions += ["key 127 0"]
            actions.append(after[2])
            if i%13==0:
                actions += ["menu 54", before[2], "menu 55", after[2]]
            raw = after[0]
        yield f"history{mode}-{batch}", [initial], actions


prove([*cases(51,"\ufeffone\r\ntwo\r\nthree\r\n"), *cases(59,"one\rtwo\nthree\r\nfour\n")])
