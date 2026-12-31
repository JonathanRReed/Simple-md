#!/usr/bin/env python3
"""Run Windows store and session tests, forced stops, and random mixed work.

A failure does not stop the rest. The end names every part that failed, and the exit code is 1.

Works natively on Windows (e.g. GitHub windows-latest) and under Wine on Linux.
Run from blood/:
    python3 -B windows/saving-proofs.py [STOPS] [--dir DIR] [--exe APP_EXE]
"""

import argparse
import collections
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time
import traceback


failures = []


def part(label, work):
    """Run one part to its end or its first error, and go on with the next."""
    print(f"=== {label} ===", flush=True)
    try:
        work()
    except Exception as e:
        if isinstance(e, subprocess.CalledProcessError):
            why = f"exit code {e.returncode}"
        elif isinstance(e, subprocess.TimeoutExpired):
            why = f"not finished after {e.timeout} s"
        else:
            traceback.print_exc()
            why = repr(e)[:300]
        failures.append(f"{label}: {why}")
        print(f"FAILED {failures[-1]}", flush=True)


def run_cmd(cmd, cwd, env, timeout=1800, label=""):
    part(label or " ".join(map(str, cmd)), lambda: subprocess.run(cmd, cwd=cwd, env=env, check=True, timeout=timeout))


def win_path(p: Path, use_wine: bool) -> str:
    s = str(p.resolve())
    if use_wine:
        return "Z:" + s
    return s


def run_attack(bench_cmd, use_wine: bool, rounds: int = 3200, seed: int = 1223):
    """Run 60 interrupt-kill cycles (240 kills) and concurrent external-writer races."""
    rng = random.Random(seed)

    def kill_once(root: Path, op: str, delay: float = 0.0):
        with subprocess.Popen([*bench_cmd, op, win_path(root, use_wine)], stdout=subprocess.PIPE) as p:
            got = p.stdout.read(1)
            assert got == b".", (op, p.poll(), got)
            if delay:
                time.sleep(delay)
            p.kill()
            rc = p.wait(timeout=15)
            assert rc != 0, (op, rc)

    for i in range(60):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            doc = root / "doc"
            doc.write_bytes(b"base")
            op = ["burst", "before", "compact"][i % 3]
            kill_once(root, op, rng.random() * 0.009 if op == "compact" else 0.0)
            for _ in range(2):
                kill_once(root, "recover")
            subprocess.run([*bench_cmd, "inspect", win_path(root, use_wine)], check=True, timeout=30)
            kill_once(root, "clear", rng.random() * 0.0002)
            assert doc.read_bytes() == b"base"
    print("60 cycles, 240 kills passed", flush=True)

    def patient_open(doc: Path):
        deadline = time.monotonic() + 10.0
        while True:
            try:
                return doc.open("r+b", buffering=0)
            except (FileNotFoundError, PermissionError):
                if time.monotonic() > deadline:
                    raise
                time.sleep(0.0005)

    def patient_replace(src: Path, dst: Path):
        deadline = time.monotonic() + 10.0
        while True:
            try:
                os.replace(src, dst)
                return
            except PermissionError:
                if time.monotonic() > deadline:
                    raise
                time.sleep(0.0005)

    def safe_read(p: Path) -> bytes:
        try:
            return p.read_bytes()
        except (FileNotFoundError, PermissionError):
            return b""

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        doc = root / "doc"
        totals = collections.Counter()
        with subprocess.Popen(
            [*bench_cmd, "race", win_path(doc, use_wine), str(rounds)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        ) as p:
            for i in range(rounds):
                seed = f"seed{i}".encode()
                other = f"other{i}".encode()
                local = f"local{i}".encode()
                doc.write_bytes(seed)
                kind = i % 4
                p.stdin.write(b".")
                p.stdin.flush()
                time.sleep(rng.uniform(0, 0.008))
                if kind == 1:
                    tmp = root / "tmp"
                    tmp.write_bytes(other)
                    seen = safe_read(doc)
                    patient_replace(tmp, doc)
                else:
                    with patient_open(doc) as f:
                        seen = f.read()
                        if kind != 2:
                            f.seek(0)
                            f.truncate()
                        if kind == 3:
                            f.write(other[:3])
                            time.sleep(rng.uniform(0, 0.012))
                            f.write(other[3:])
                        else:
                            f.write(other)
                line = p.stdout.readline().rstrip(b"\r\n")
                status, _, baseline = line.partition(b" ")
                assert status, p.poll()
                totals[status.decode()] += 1
                files = [safe_read(x) for x in root.iterdir() if x.is_file()]
                if not any(other in b for b in files) and other not in baseline:
                    totals[f"outside lost {kind}"] += 1
                if status in (b"saved", b"conflict") and not any(local in b for b in files) and local not in seen:
                    totals[f"blind external overwrite {kind}"] += 1
                for x in list(root.iterdir()):
                    if x != doc:
                        try:
                            x.unlink()
                        except OSError:
                            pass
            assert p.wait(timeout=30) == 0
        print(rounds, dict(totals), flush=True)
        bad_kinds = (
            ("outside lost 0", "outside lost 1", "outside lost 2")
            if use_wine
            else ("outside lost 0", "outside lost 1", "outside lost 2", "outside lost 3")
        )
        for bad in bad_kinds:
            assert bad not in totals, (bad, dict(totals))


def main():
    parser = argparse.ArgumentParser(description="Run Windows saving proofs.")
    parser.add_argument("stops", nargs="?", type=int, default=2000, help="Number of forced stops (default 2000)")
    parser.add_argument("--dir", default="build/windows-store-tests", help="Directory containing store-tests.exe, session-tests.exe, storebench.exe")
    parser.add_argument("--races", type=int, default=3200, help="Concurrent external-writer race rounds (default 3200)")
    parser.add_argument("--seed", type=int, default=1223, help="PRNG seed for interrupt kills and races (default 1223)")
    parser.add_argument("--exe", default="", help="Optional packaged SimpleMD Blood.exe for headless app saving proofs")
    args = parser.parse_args()

    blood = Path(__file__).resolve().parents[1]
    bins = (blood / args.dir).resolve() if not Path(args.dir).is_absolute() else Path(args.dir).resolve()
    store_exe = bins / "store-tests.exe"
    session_exe = bins / "session-tests.exe"
    bench_exe = bins / "storebench.exe"
    for p in (store_exe, session_exe, bench_exe):
        assert p.is_file(), f"Missing binary: {p} (build on Linux with ./windows/store-tests)"

    use_wine = sys.platform != "win32"
    prefix = ["wine"] if use_wine else []
    env = dict(os.environ, MAC_SLOT_HELD="windows", PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    if use_wine:
        env.setdefault("WINEDEBUG", "-all")

    fixtures = (blood.parent / "app/test/fixtures/bytes").resolve()
    env_session = dict(env, SESSION_FIXTURES=win_path(fixtures, use_wine))

    run_cmd([*prefix, str(store_exe)], cwd=blood / "pkg/store", env=env, timeout=300, label="store tests")
    run_cmd([*prefix, str(session_exe)], cwd=blood, env=env_session, timeout=600, label="session tests (includes 200,000 random edits)")
    run_cmd([*prefix, str(bench_exe), "merge"], cwd=blood, env=env, timeout=300, label="250,000 random three-way merges")
    run_cmd([*prefix, str(bench_exe), str(args.stops)], cwd=blood, env=env, timeout=max(600, args.stops), label=f"{args.stops} forced TerminateProcess stops")
    if not use_wine:
        run_cmd([sys.executable, "-B", str(blood / "pkg/store/bench/concurrent_lock.py"), str(bench_exe), "2000"], cwd=blood, env=env, timeout=600, label="2,000 concurrent folder-lock rounds (threads + processes + TerminateProcess while locked)")
    part(f"Interrupt kills (240) and concurrent races ({args.races}, seed={args.seed})",
         lambda: run_attack([*prefix, str(bench_exe)], use_wine=use_wine, rounds=args.races, seed=args.seed))

    if args.exe:
        app_exe = Path(args.exe).resolve()
        assert app_exe.is_file(), app_exe
        if use_wine:
            with tempfile.TemporaryDirectory() as td:
                wrap = Path(td) / "app"
                wrap.write_text(
                    "#!/usr/bin/env python3\n"
                    "import os, re, subprocess, sys, tempfile\n"
                    "from pathlib import Path\n"
                    f"exe = {str(app_exe)!r}\n"
                    "env = dict(os.environ)\n"
                    "for k in ('SIMPLEMD_BLOOD_HOME', 'SIMPLEMD_BLOOD_EDIT_ONLY', 'SIMPLEMD_LIVE_PICTURES', 'WINEHOME'):\n"
                    "    v = env.get(k, '')\n"
                    "    if v.startswith('/'): env[k] = 'Z:' + v\n"
                    "if 'HOME' in env and env['HOME'].startswith('/'): env['WINEHOME'] = 'Z:' + env['HOME']\n"
                    "argv = list(sys.argv[1:])\n"
                    "tmp_script = None\n"
                    "for i, a in enumerate(argv):\n"
                    "    if a == '--headless-drive' and i + 1 < len(argv):\n"
                    "        src = Path(argv[i + 1]).read_text()\n"
                    "        rewritten = re.sub(r'(?m)^(open )(/.*)$', r'\\1Z:\\2', src)\n"
                    "        fd, name = tempfile.mkstemp(prefix='wine-steps-')\n"
                    "        os.close(fd)\n"
                    "        Path(name).write_text(rewritten)\n"
                    "        tmp_script = Path(name)\n"
                    "        argv[i + 1] = 'Z:' + name\n"
                    "    elif a.startswith('/') and (i == 0 or argv[i - 1] != '--headless-drive'):\n"
                    "        argv[i] = 'Z:' + a\n"
                    "if env.get('WINE_MAP_STDERR') == '1':\n"
                    "    try:\n"
                    "        p = subprocess.Popen(['wine', exe, *argv], env=env, stderr=subprocess.PIPE)\n"
                    "        assert p.stderr is not None\n"
                    "        for line in iter(p.stderr.readline, b''):\n"
                    "            line = re.sub(rb'Z:([\\\\/][^\\]\\r\\n]+)', lambda m: m.group(1).replace(b'\\\\', b'/'), line)\n"
                    "            sys.stderr.buffer.write(line)\n"
                    "            sys.stderr.buffer.flush()\n"
                    "        sys.exit(p.wait())\n"
                    "    finally:\n"
                    "        if tmp_script and tmp_script.exists(): tmp_script.unlink()\n"
                    "else:\n"
                    "    os.execvpe('wine', ['wine', exe, *argv], env)\n"
                )
                wrap.chmod(0o755)
                for proof in ("watch_save", "recovered", "recovered_gone", "rename_watch", "draft_limit", "follow_save", "other_note_undo", "watch_profile"):
                    penv = dict(env, WINE_MAP_STDERR="1") if proof == "rename_watch" else env
                    run_cmd([sys.executable, "-B", str(blood / "app/proof" / f"{proof}.py"), str(wrap)], cwd=blood, env=penv, timeout=300, label=f"app proof {proof}")
                run_cmd([sys.executable, "-B", str(blood / "windows/busy_file.py"), str(wrap), *prefix, str(bench_exe)], cwd=blood, env=env, timeout=120, label="a note another program holds open")
                run_cmd([sys.executable, "-B", str(blood / "app/proof/loop_kills.py"), str(wrap), "100"], cwd=blood, env=env, timeout=300, label="app proof loop_kills (100)")
        else:
            for proof in ("watch_save", "recovered", "recovered_gone", "rename_watch", "draft_limit", "follow_save", "other_note_undo", "stream_draft", "missing_reader", "only_copy", "written_back", "picture_flush", "typed_while_naming", "picture_new_note", "ways_out", "compare_answers", "share_first", "unwritten_draft", "recovered_keep", "outside_cursor", "shared_note", "mixed_kills", "watch_profile", "watch_lock_parity", "watch_settle_parity", "watch_words_git_parity", "compare_marks", "edit_while_saved"):
                # Starting a program is slow on Windows, so these two run fewer rounds than on Linux.
                rounds = {"mixed_kills": ["24"], "shared_note": ["40"]}.get(proof, [])
                run_cmd([sys.executable, "-B", str(blood / "app/proof" / f"{proof}.py"), str(app_exe), *rounds], cwd=blood, env=env, timeout=300, label=f"app proof {proof}")
            run_cmd([sys.executable, "-B", str(blood / "windows/busy_file.py"), str(app_exe), str(bench_exe)], cwd=blood, env=env, timeout=120, label="a note another program holds open")
            run_cmd([sys.executable, "-B", str(blood / "app/proof/loop_kills.py"), str(app_exe), "100"], cwd=blood, env=env, timeout=300, label="app proof loop_kills (100)")

    if failures:
        print(f"{len(failures)} part(s) of the Windows saving proofs failed:", *failures, sep="\n  ", flush=True)
        sys.exit(1)
    print(f"Windows saving proofs passed ({args.stops} forced stops, {args.races} races).", flush=True)


if __name__ == "__main__":
    main()
