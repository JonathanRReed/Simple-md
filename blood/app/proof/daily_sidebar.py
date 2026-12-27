"""Exercise tab layout through ordinary menu dispatch and restarts with private config."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    config = home/"config"
    note = root/"North.md"
    note.write_text("First")
    peer = root/"East.md"
    peer.write_text("Second")
    steps = root/"steps"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu")

    def run(*actions):
        steps.write_text("\n".join([f"open {note}", f"open {peer}", "size 1100 640", *actions]))
        result = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env,
                                capture_output=True, text=True, timeout=15)
        assert result.returncode == 0, (actions, result.stderr)
        assert note.read_text()=="First" and peer.read_text()=="Second"

    config.write_text("# Tabs\nautosave = false\n")
    run("sidebar 0", "menu 194", "sidebar 180", "choices North.md|East.md", "resize-tabs 301", "sidebar 301")
    run("sidebar 301", "drag-tabs 340", "sidebar 340", "key 27 0", "sidebar 301",
        "to 385 240", "sidebar 301", "menu 194", "sidebar 0")
    hidden = config.read_text()
    assert hidden.startswith("# Tabs\n") and "tab-style = sidebar" in hidden and "sidebar-collapsed = true" in hidden, hidden
    run("sidebar 0", "menu 194", "sidebar 301")
    for raw, width in [("1", 140), ("250.7", 251), ("900", 420)]:
        config.write_text(f"tab-style = sidebar\nsidebar-width = {raw}\n")
        run(f"sidebar {width}", "menu 108", "at First", f"sidebar {width}")
    config.write_text("tab-style = top\nsidebar-width = 301\n")
    run("sidebar 0", "menu 194", "sidebar 301", "key 27 0", "sidebar 0")
    run("menu 36", "type Show Tab Sidebar", "choices Show Tab Sidebar", "key 13 0", "sidebar 301",
        "menu 36", "type Hide Tab Sidebar", "choices Hide Tab Sidebar", "key 13 0", "sidebar 0",
        "menu 36", "type Files in This Folder", "choices Files in This Folder…", "key 27 0")
    config.write_text("folder-files = false\n")
    for label in ["Files in This Folder", "Next File in Folder", "Previous File in Folder"]:
        run("menu 36", "type "+label, "choices", "key 27 0")
print("Tab style, saved collapse and clamped widths passed")
