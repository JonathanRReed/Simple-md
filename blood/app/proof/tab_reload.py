"""Reopen after a rewrite, both with a different owner and with no owner."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time
from drive_cases import source

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    def drive(name, initial, before, replacement, after):
        # The edit guard owns recovered drafts. Give each launch a fresh guard.
        root = Path(tmp).resolve()/name
        root.mkdir()
        peer = root/"Peer.md"
        peer.write_text("Peer")
        home = root/"profile"
        home.mkdir()
        (home/"config").write_text("autosave=false\n")
        path = root/(name+".md")
        if initial is not None:
            path.write_text(initial)
        marker = home/"ready.png"
        steps = home/"steps"
        steps.write_text("\n".join([*before, f"shot {marker}", "wait-for-writer", *after,
                                    "menu 7", "quit?"]).format(note=path, peer=peer))
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                   SIMPLEMD_BLOOD_DRAW="cpu")
        with subprocess.Popen([sys.argv[1], "--headless-drive", steps, path], env=env,
                              stderr=subprocess.PIPE, text=True) as proc:
            until = time.monotonic()+10
            while not marker.exists():
                assert proc.poll() is None and time.monotonic()<until, (name, proc.stderr.read()[-400:])
                time.sleep(.01)
            assert (path.read_text() if path.exists() else None)==initial
            path.write_bytes(replacement)
            (root/".writer-done").touch()
            log = proc.communicate(timeout=25)[1]
            assert not proc.returncode, (name, log[-500:])
        assert path.read_bytes()==replacement and peer.read_text()=="Peer"

    drive("draft", None, ["writing-select 0 0", "type Draft", source("Draft")], b"On disk",
          ["open {note}", "tab-count 2", source("On disk"), "menu 101", source("Draft")])
    drive("closed", "Original", ["tab-count 1", "open {peer}", "menu 108", source("Original"),
          "menu 51", "writing-select 0 0", "type Discard", source("DiscardOriginal"),
          "close-choice discard", "menu 101", source("Peer")], "New 猫".encode(),
          ["menu 38", "in-read", source("New 猫"), "tab-count 2"])
    # Each invalid byte expands to a three-byte replacement character.
    # The file fits the editor until decoded. Check the new heading as well as the mode.
    drive("large", "# Small\n", ["at Small"], b"# Rewritten\n\n"+b"\xff"*7_000_000,
          ["reader-idle", "reader-idle", "at Rewritten", "menu 51", "in-read", "menu 101"])
    print("Draft, discarded edit and oversized rewrite stayed separate")
