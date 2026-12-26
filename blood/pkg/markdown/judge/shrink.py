"""Shrinks the documents on which two parsers differ to their smallest form.
  mdbench compare ENGINE dump < records | python3 -I shrink.py JUDGE MDBENCH ENGINE [MAX]
Prints each smallest form once, with how many documents led to it."""
import collections, re, struct, subprocess, sys


class Server:
    def __init__(self, *cmd):
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def ask(self, doc):
        self.p.stdin.write(struct.pack("<I", len(doc)) + doc)
        self.p.stdin.flush()
        size = struct.unpack("<I", self.p.stdout.read(4))[0]
        return self.p.stdout.read(size)


def shrink(doc, differs):
    size = max(1, len(doc) // 2)
    while True:
        i, smaller = 0, False
        while i < len(doc):
            tried = doc[:i] + doc[i + size:]
            if differs(tried):
                doc, smaller = tried, True
            else:
                i += size
        if size == 1 and not smaller:
            break
        size = max(1, size // 2)
    for old, new in ((rb"[c-z0-9]", b"a"), (rb"[\x80-\xff]+", b"a"), (rb"\t", b"    "), (rb"[-;:.,?!)(|&\"'/#+=]", b"a")):
        for m in reversed(list(re.finditer(old, doc))):
            tried = doc[:m.start()] + new + doc[m.end():]
            if differs(tried):
                doc = tried
    return doc


# Differences that are listed in the README. A document that shrinks to one of them is only counted.
KNOWN = {
    "NUL in a bare address": rb"www\.[^ ]*\x00",
    "task after a byte order mark": rb"^\xef\xbb\xbf",
    "1- [x] taken for a task": rb"[0-9][^.) ] ?\[[ xX]\]",
    "words lost in [^...]": rb"\[\\?\^(?s:.*)\]",
    "the title is empty": rb"""(""|''|\(\))""",
    "title without the end of its line": rb"\]: *\S+ *\n *[\"'(]",
    "vertical tab or form feed before [x]": rb"[\x0b\x0c] ?\[[ xX]\]",
    "vertical tab or form feed before - [x]": rb"[\x0b\x0c](?:[-+*]|\d+[.)]) ?\[[ xX]\]",
    "vertical tab or form feed beside :-": rb"[\x0b\x0c]:-|-:[\x0b\x0c]",
    "U+FFFE and U+FFFF": rb"&#(?i:xfff[ef]|6553[45]);",
    "declaration after an open comment": rb"<!--(?s:.*)<![A-Za-z\[]",
}


def is_text(doc):
    try:
        doc.decode()
        return True
    except UnicodeDecodeError:
        return False


def main():
    judge, bench, engine = sys.argv[1:4]
    most = int(sys.argv[4]) if len(sys.argv) > 4 else 200
    a, b = Server(judge, "serve"), Server(bench, "serve", engine)
    differs = lambda d: d and is_text(d) and (b.ask(d).startswith(b"FAULT") if engine == "github" else a.ask(d) != b.ask(d))
    found = collections.Counter()
    data = sys.stdin.buffer
    seen = 0
    while seen < most:
        head = data.read(4)
        if len(head) < 4:
            break
        doc = data.read(struct.unpack("<I", head)[0])
        seen += 1
        small = shrink(doc, differs)
        fault = b.ask(small).startswith(b"FAULT")
        if not fault and re.search(rb"<a [^>]*>((?!</a>)(?s:.))*<a ", a.ask(small)):
            found["cmark puts a link inside a link"] += 1
            continue
        name = None if fault else next((name for name, form in KNOWN.items() if re.search(form, small)), None)
        found[name or small] += 1
    for name in [*KNOWN, "cmark puts a link inside a link"]:
        if found[name]:
            print(f"{found.pop(name):5} known: {name}")
    for small, count in found.most_common(12):
        print(f"{count:5} {small!r}\n      judge {a.ask(small)!r}\n      ours  {b.ask(small)!r}")
    print(f"{seen} documents, {len(found)} smallest forms")


main()
