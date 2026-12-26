"""files.py FOLDER SNAPSHOTS: writes the files that speed is measured on, the same ones every time."""
import glob, os, random, sys

out, pages = sys.argv[1], sys.argv[2]
r = random.Random(7)
words = "the of and to in is that it was for on are as with his they at be this have from or one had by word but not what all were we when your can said there use an each which she do how their if will up other about out many then them these so some her would make like him into time has look two more write go see number no way could people my than first water been call who oil its now find long down day did get come made may part".split()
han = [chr(0x4E00 + 7 * i) for i in range(2500)]

def sentence():
    n = r.randint(6, 18); s = [r.choice(words) for _ in range(n)]
    k = r.randint(0, 11); i = r.randrange(n)
    if k == 0: s[i] = f"**{s[i]}**"
    if k == 1: s[i] = f"*{s[i]}*"
    if k == 2: s[i] = f"`{s[i]}`"
    if k == 3: s[i] = f"[{s[i]}](https://example.com/{s[i]})"
    return " ".join(s).capitalize() + "."

def paragraph(): return " ".join(sentence() for _ in range(r.randint(2, 7)))
def prose():
    k = r.randint(0, 14)
    if k == 0: return "## " + sentence()[:-1] + "\n\n"
    if k == 1: return "".join(f"- {sentence()}\n" for _ in range(r.randint(2, 6))) + "\n"
    return paragraph() + "\n\n"
def table():
    c = r.randint(3, 6)
    row = lambda: "| " + " | ".join(r.choice(words) + (f" {r.randint(0, 9999)}" if r.random() < .5 else "") for _ in range(c)) + " |\n"
    return row() + "|" + " --- |" * c + "\n" + "".join(row() for _ in range(r.randint(20, 400))) + "\n"
def code():
    line = lambda: "    " * r.randint(0, 3) + f"let {r.choice(words)} = {r.choice(words)}({r.randint(0, 99)}, \"{r.choice(words)}\"); // {r.choice(words)}\n"
    return sentence() + "\n\n```js\n" + "".join(line() for _ in range(r.randint(10, 120))) + "```\n\n"
def cjk(): return "".join(r.choice(han) + ("，" if r.random() < .06 else "") for _ in range(r.randint(60, 300))) + "。" + ("**" + r.choice(han) * 2 + "**" if r.random() < .3 else "") + "\n\n"
texts = [open(p, encoding="utf-8").read() for p in sorted(glob.glob(pages + "/*.md"))]
def readme(): return texts.pop(0) + "\n\n" if texts and not texts.append(texts[0]) else ""

def write(name, make, size):
    path = os.path.join(out, name + ".md")
    if os.path.exists(path): return
    parts, n = [], 0
    while n < size: p = make(); parts.append(p); n += len(p.encode())
    open(path, "w", encoding="utf-8", newline="").write("".join(parts))

os.makedirs(out, exist_ok=True)
M = 1000000
for name, make in [("prose", prose), ("tables", table), ("code", code), ("readme", readme), ("line", lambda: sentence() + " "), ("cjk", cjk)]:
    write(name, make, 5 * M)
write("prose50", prose, 50 * M)
