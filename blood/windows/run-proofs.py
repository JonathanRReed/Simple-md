#!/usr/bin/env python3
"""Run headless proofs from blood on real Windows. Only disposable inputs and profiles."""

import concurrent.futures
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

assert sys.platform == "win32"
exe = Path(sys.argv[1]).resolve()
assert exe.is_file(), exe
proof = Path("app/proof")
logs = Path("build/windows-proofs")
logs.mkdir(exist_ok=True, parents=True)
# A temporary note under the checkout inherits the checkout's project root.
# Keep fixtures outside the checkout, even if the runner chooses another drive.
tmp_base = Path(os.environ.get("RUNNER_TEMP", tempfile.gettempdir())) / "win-tmp"
tmp_base.mkdir(exist_ok=True, parents=True)

names = re.search(
    r'names = """(.*?)""".split\(\)',
    Path("linux/app-proofs").read_text(encoding="utf-8"),
    re.S,
)[1].split() + ["home_grant"]


def find_sh():
    for candidate in (
        shutil.which("sh"),
        r"C:\Program Files\Git\bin\sh.exe",
        r"C:\Program Files\Git\usr\bin\sh.exe",
    ):
        if candidate and Path(candidate).is_file():
            return candidate
    raise RuntimeError("sh.exe not found")


SH = find_sh()


def select_names(args):
    if len(args) == 2 and args[0] == "--shard":
        index, total = map(int, args[1].split("/"))
        assert 1 <= index <= total
        return [name for i, name in enumerate(names) if i % total == index - 1]
    return args or names


def run(name):
    script = proof / (name + ".py")
    if script.exists():
        cmd = [sys.executable, "-B", str(script), str(exe)]
    else:
        cmd = [SH, str(proof / name), str(exe)]
    with tempfile.TemporaryDirectory(dir=tmp_base) as root:
        log_path = logs / name
        with log_path.open("w", encoding="utf-8", errors="replace") as log:
            if name in ("night_pages", "run"):
                cmd.append(Path(root).as_posix())
            env = dict(
                os.environ,
                MAC_SLOT_HELD="windows",
                PYTHONUTF8="1",
                PYTHONIOENCODING="utf-8",
                PYTHON=sys.executable,
                HOME=root,
                USERPROFILE=root,
                SIMPLEMD_BLOOD_HOME=str(Path(root) / "home"),
                SIMPLEMD_BLOOD_DRAW="cpu",
                SIMPLEMD_LIVE_PICTURES=str(Path(root) / "live"),
                TMPDIR=root,
                TMP=root,
                TEMP=root,
            )
            try:
                result = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=360)
                status = "FAIL" if result.returncode else "PASS"
            except subprocess.TimeoutExpired:
                status = "TIMEOUT"
        if status != "PASS":
            tail = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-30:]
            print(f"{status} {name}\n" + "\n".join(f"  | {line}" for line in tail), flush=True)
        else:
            if name == "volumes":
                print(log_path.read_text(encoding="utf-8"), flush=True)
            print(status, name, flush=True)
        return status == "PASS"


chosen = select_names(sys.argv[2:])
print("windows proofs count", len(chosen), "exe", exe, flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    results = list(pool.map(run, chosen))
print("passed", sum(results), "of", len(results), flush=True)
sys.exit(not all(results))
