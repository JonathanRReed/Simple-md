"""Headless CLI proof covering CLI-50, CLI-61, CLI-87, CLI-102, CLI-123, CLI-139."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root / "home"
    home.mkdir()
    (home / "config").write_text("autosave = false\n")
    north = root / "North.md"
    south = root / "South.md"
    north.write_text("North content")
    south.write_text("South content")
    base_env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home),
                    SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")

    # 1. CLI-50: Export without activating or altering a visible/running tab.
    ready = root / "tab-ready.png"
    done = root / ".writer-done"
    steps = root / "steps-cli50"
    steps.write_text("\n".join([
        f"open {north}",
        "source-bytes North content",
        f"shot {ready}",
        "wait-for-writer",
        "source-bytes North content",
    ]))
    with subprocess.Popen([exe, "--headless-drive", steps], env=base_env, stderr=subprocess.PIPE, text=True) as reader:
        end = time.monotonic() + 10
        while not ready.exists():
            assert reader.poll() is None and time.monotonic() < end
            time.sleep(0.01)
        out_html = root / "exported.html"
        out_pdf = root / "exported.pdf"
        exp_env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "no-profile"))
        subprocess.run([exe, "export", south, "--format", "html", "-o", out_html], env=exp_env, check=True, timeout=15)
        subprocess.run([exe, "export", south, "--format", "pdf", "-o", out_pdf], env=exp_env, check=True, timeout=15)
        assert "South content" in out_html.read_text() and out_pdf.stat().st_size > 100
        assert not (root / "no-profile").exists()
        done.touch()
        err = reader.communicate(timeout=10)[1]
        assert reader.returncode == 0, err[-500:]
    done.unlink(missing_ok=True)
    print("CLI-50 export without tab activation passed", flush=True)

    # 2. CLI-61: Connection timeout fails cleanly (15s default in CLI_CONNECT_MS, accelerated here to 200ms).
    steps61 = root / "steps-cli61"
    steps61.write_text("source-bytes North content\n")
    env61 = dict(base_env, SIMPLEMD_BLOOD_CALLER_TEST="1",
                 SIMPLEMD_BLOOD_TEST_CONNECT_MS="200", SIMPLEMD_BLOOD_TEST_STALL_READY="1")
    t0 = time.monotonic()
    p61 = subprocess.run([exe, "--headless-drive", steps61, "--wait", north],
                         env=env61, capture_output=True, text=True, timeout=5)
    elapsed = time.monotonic() - t0
    assert p61.returncode == 1 and elapsed < 2.0, (p61.returncode, elapsed, p61.stderr)
    print("CLI-61 Unix connection timeout failure passed", flush=True)

    # 3. CLI-102: Reader child process failure (SIGKILL) while caller waits causes caller to exit 1 promptly.
    ready102 = root / "ready102.png"
    steps102 = root / "steps-cli102"
    steps102.write_text("\n".join([
        "wait-source",
        "source-bytes North content",
        f"shot {ready102}",
        "wait-for-writer",
    ]))
    env102 = dict(base_env, SIMPLEMD_BLOOD_CALLER_TEST="1")
    with subprocess.Popen([exe, "--headless-drive", steps102, "--wait", north],
                          env=env102, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True) as caller:
        end = time.monotonic() + 10
        while not ready102.exists():
            assert caller.poll() is None and time.monotonic() < end
            time.sleep(0.01)
        # Find the spawned reader child process (PPID == caller.pid) and SIGKILL it.
        children = subprocess.check_output(["pgrep", "-P", str(caller.pid)], text=True).split()
        assert children, "Expected spawned reader child"
        for pid in children:
            os.kill(int(pid), signal.SIGKILL)
        code = caller.wait(timeout=5)
        assert code == 1, f"Expected caller exit 1 on reader crash, got {code}"
    print("CLI-102 caller rejects killed reader child passed", flush=True)

    # 4. CLI-87: Coalesce rapid chunks while a render is pending, and keep only exact accepted prefix at 1 MiB.
    m1 = root / "coal1.png"
    m2 = root / "coal2.png"
    steps87 = root / "steps-cli87"
    steps87.write_text("\n".join([
        "reader-idle",
        "feed 5 0",
        f"shot {m1}",
        "wait-for-writer",
        "reader-idle",
        "reader-idle",
        "feed 20 1",
        "feed-renders-max 2",
        "source-bytes AlphaBetaGammaDelta!",
    ]))
    with subprocess.Popen([exe, "--headless-drive", steps87, "--follow", "-"],
                          env=base_env, stdin=subprocess.PIPE, stderr=subprocess.PIPE) as p87:
        p87.stdin.write(b"Alpha")
        p87.stdin.flush()
        end = time.monotonic() + 8
        while not m1.exists():
            assert p87.poll() is None and time.monotonic() < end
            time.sleep(0.01)
        # Wait briefly so the driver enters wait-for-writer, then burst chunks while render is held.
        time.sleep(0.05)
        for chunk in (b"Beta", b"Gamma", b"Delta!"):
            p87.stdin.write(chunk)
            p87.stdin.flush()
            time.sleep(0.01)
        p87.stdin.close()
        done.touch()
        code = p87.wait(timeout=10)
        err = p87.stderr.read()
        assert code == 0 and b"FAILED" not in err, err[-500:]
    done.unlink(missing_ok=True)
    # Full accepted prefix verification at 1 MiB with multi-byte UTF-8 straddling boundary.
    overflow_file = root / "overflow.md"
    prefix_bytes = b"HEAD\n\n" + b"x" * (1048574 - 6)
    assert len(prefix_bytes) == 1048574
    overflow_file.write_bytes(prefix_bytes + "🌙".encode() + b"TRAILING")
    steps87b = root / "steps-cli87b"
    steps87b.write_text("reader-idle\nfeed 1048574 1\ninput-equals 1048574\n")
    with overflow_file.open("rb") as data:
        p87b = subprocess.run([exe, "--headless-drive", steps87b, "--follow", "-"],
                              env=base_env, stdin=data, capture_output=True, timeout=14)
        assert p87b.returncode == 1 and b"1 MiB" in p87b.stderr and b"FAILED" not in p87b.stderr, p87b.stderr
    print("CLI-87 coalesced bursts and exact UTF-8 1 MiB boundary passed", flush=True)

    # 5. CLI-123: Live window transfer (detach followed tab via menu 104) ends old render stream without interrupting another doc.
    # The killed and refused streams above left recovery drafts, which would open as extra tabs.
    for draft in (root / ".drafts").glob("*.smd"):
        draft.unlink()
    m123 = root / "move123.png"
    steps123 = root / "steps-cli123"
    steps123.write_text("\n".join([
        "reader-idle",
        "feed 5 0",
        f"open {south}",
        "source-bytes South content",
        "menu 103",        # Switch back to followed stdin tab
        "source-bytes First",
        "menu 104",        # Move followed stdin tab to a new window -> changes host -> ends old stream!
        "reader-idle",
        f"shot {m123}",
        "wait-for-writer",
        "reader-idle",
        "source-bytes First",
    ]))
    with subprocess.Popen([exe, "--headless-drive", steps123, "--follow", "-"],
                          env=base_env, stdin=subprocess.PIPE, stderr=subprocess.PIPE) as p123:
        p123.stdin.write(b"First")
        p123.stdin.flush()
        end = time.monotonic() + 8
        while not m123.exists():
            assert p123.poll() is None and time.monotonic() < end
            time.sleep(0.01)
        try:
            p123.stdin.write(b"More")
            p123.stdin.flush()
        except BrokenPipeError:
            pass
        p123.stdin.close()
        done.touch()
        code = p123.wait(timeout=10)
        err = p123.stderr.read()
        assert code == 0 and b"FAILED" not in err, err[-500:]
    done.unlink(missing_ok=True)
    assert south.read_text() == "South content"
    print("CLI-123 live window transfer ends stream and preserves peer document passed", flush=True)

    # 6. CLI-139: Reject installation from temporary disk image (/Volumes/SimpleMD/...) & AppTranslocation (Mac) or .mount_ (Linux).
    blocked_paths = (
        ("/tmp/.mount_simplemd/simplemd-blood",)
        if sys.platform == "linux"
        else (
            "/Volumes/SimpleMD/SimpleMD Blood.app/Contents/MacOS/simplemd-blood",
            "/private/var/folders/xx/AppTranslocation/1234/d/SimpleMD Blood.app/Contents/MacOS/simplemd-blood",
        )
    )
    want_msg = "unpack" if sys.platform == "linux" else "Applications"
    for fake_bin in blocked_paths:
        env139 = dict(base_env, SIMPLEMD_BLOOD_TEST_INSTALL_PATH=fake_bin)
        dest_dir = root / "install-blocked"
        p139 = subprocess.run([exe, "--install-command", str(dest_dir)],
                              env=env139, capture_output=True, text=True, timeout=5)
        assert p139.returncode == 1 and want_msg in p139.stderr and not dest_dir.exists(), (fake_bin, p139.stderr)
    good_bin = (
        "/opt/simplemd-blood/bin/simplemd-blood"
        if sys.platform == "linux"
        else "/Volumes/External/Applications/SimpleMD Blood.app/Contents/MacOS/simplemd-blood"
    )
    good_dest = root / "install-allowed"
    p139_ok = subprocess.run([exe, "--install-command", str(good_dest)],
                             env=dict(base_env, SIMPLEMD_BLOOD_TEST_INSTALL_PATH=good_bin),
                             capture_output=True, text=True, timeout=5)
    assert p139_ok.returncode == 0 and os.readlink(good_dest / "simplemd-blood") == good_bin, (p139_ok.returncode, p139_ok.stderr)
    print("CLI-139 temporary disk image and translocated install rejection passed", flush=True)
