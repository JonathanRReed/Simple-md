"""Run in the editor directory via run.sh. Each process opens one file."""
import math
import subprocess
from pathlib import Path

BLOCK = """## Morning survey / 水辺

We followed the **north bank** 🦦 until the path turned inland.
At the bridge, the tracks disappeared under last night's rain.
家族 👨‍👩‍👧‍👦   ·   日本 🇯🇵   ·   café

| Station | Depth | Temp |
|---------|------:|-----:|
| A1      | 32 cm |  8 C |
| A2      | 55 cm |  7 C |

```blood
fn depth(cm: u64) -> u64 { cm * 10 }
```

""" + "A line of willows marks the edge of the water. " * 30 + "\n\n"


def generate(n, nl):
    block = BLOCK.replace("\n", nl).encode()
    half = n // 2
    copies, rest = divmod(half, len(block))
    # End padding on a line boundary. The middle always starts a heading.
    # Keep the final paragraph visible even on the EOF typing pass.
    tail = (nl + "Last observation." + nl).encode()
    if rest < len(tail):
        copies -= 1
        rest += len(block)
    data = block * copies + b"." * (rest - len(tail)) + tail
    path = Path(f"build/{n}.md")
    path.write_bytes(data * 2)
    assert path.stat().st_size == n
    return path


def summary(values):
    values.sort()
    return "/".join(f"{values[math.ceil(len(values)*q)-1]/1e6:.3f}" for q in (.5, .95, 1))


def run(mode, size, nl, extra=()):
    path = generate(size, nl)
    cmd = ["build/typing", mode, str(path), str(size // 2), *extra]
    print(*cmd, flush=True)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=12)
    except subprocess.TimeoutExpired as e:
        print("timeout", (e.stderr or b"")[-400:])
        return False
    log = p.stdout + p.stderr
    Path(f"build/{mode}-{size}.log").write_text(log)
    groups = {}
    for line in log.splitlines():
        if line.startswith("frame "):
            _, label, ready, submit = line.split()
            groups.setdefault(label, ([], []))[0].append(int(ready))
            groups[label][1].append(int(submit))
        else:
            print(line)
    for label, (ready, submit) in groups.items():
        print(label, len(ready), summary(ready), summary(submit) if max(submit) else "skipped")
    print("exit", p.returncode, flush=True)
    if mode == "own":
        assert_counts = {"0": 100, "1": 100, "2": 100, "scroll": 20, "first": 1}
        if any(len(groups.get(k, ([],))[0]) != v for k, v in assert_counts.items()):
            return False
    if mode == "ime" and "IME bytes verified" not in log:
        return False
    return p.returncode == 0


if __name__ == "__main__":
    ok = True
    ok &= run("picture", 5000000, "\r\n", ["--headless-render", "pictures/middle.png"])
    for n, nl in ((10000, "\n"), (10002, "\r\n")):
        ok &= run("ime", n, nl)
    for mode in ("own", "stock"):
        for n in (10000, 250000, 1000000, 5000000):
            subprocess.run(["uptime"])
            ok &= run(mode, n, "\r\n" if n == 5000000 else "\n")
    raise SystemExit(0 if ok else 1)
