"""Exercise real AppKit menu actions with generated notes and private pasteboards."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp).resolve()
    (root/".git").mkdir()
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave = false\n")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    note = root/"A %?#.md"
    peer = root/"peer.txt"
    many = root/"many.md"
    note.write_text("# First\n\n[Local](peer.txt)\n\n## Harbor\n")
    peer.write_text("one one one")
    many.write_text("foo "*1002)
    steps = root/"steps"
    failed = []

    def play(name, actions):
        steps.write_text("\n".join(actions+["cmd q", "quit?"]))
        result = subprocess.run([sys.argv[1],"--window-drive",steps],env=env,timeout=16,
                                text=True,capture_output=True)
        if result.returncode:
            print(name,result.stderr[-350:])
            if "active 1" in result.stderr: sys.exit(1)
            failed.append(name+" "+result.stderr[-250:].strip())

    play("welcome", ["menu-check 37 0 0 0 Files in This Folder…", "info-has Drop a Markdown file", "info-has ⌘O", "info-has ⌘N",
                     f"panel {note}", "start-click open", "at First"])
    play("new", ["start-click new", "editor-value", "carets 0,0"])
    tasks = root/"tasks.md"
    tasks.write_text("- [ ] North\n- [ ] South")
    play("format", [f"open {tasks}", "menu 51", "cmd a", "cmd l", "source-bytes -␠[x]␠North␊-␠[x]␠South",
                    "cmd z", "source-bytes -␠[␠]␠North␊-␠[␠]␠South", "source-drag 6 11",
                    "cmd k", "source-bytes -␠[␠]␠[North](url)␊-␠[␠]␠South", "cmd k",
                    "source-bytes -␠[␠]␠North␊-␠[␠]␠South", "cmd z", "cmd z",
                    "source-bytes -␠[␠]␠North␊-␠[␠]␠South", "tabs edited 0"])
    prose = root/"prose.md"
    prose.write_text("The qzxvvqzxvv bird. `qzxvvqzxvv`")
    play("spelling", [f"open {prose}", "menu 51", "reader-idle", "reader-idle", "spelling-range 4 14"])
    play("links", [f"open {note}", "at Local", "right 18", "table-board peer.txt", "menu 34",
                   "key 63275 0", "cmd C", "table-board #harbor", "invoke 197",
                   "table-board A%20%25%3F%23.md#harbor", "menu 34", "at Local", "right 198",
                   f"shown {peer}", "tabs count 2", "menu 51", "in-read", "cmd 1", f"shown {note}"])
    play("keys", [f"open {peer}", "menu 51", "source-drag 0 3", "cmd-option e", "find-board one",
                  "cmd d", "carets 0,3 4,7", "cmd-shift L", "carets 0,3 4,7 8,11", "cmd u",
                  "carets 0,3 4,7", "cmd-shift U", "carets 0,3 4,7 8,11",
                  "commit [", "editor-value [one] [one] [one]", "cmd z", "editor-value one one one"])
    play("goto", [f"open {tasks}", "panel 2", "invoke 70", "carets 12,12"])
    play("replace", [f"open {peer}", "cmd-option f", "literal one", "matches 3 matches", "menu 79",
                     "editor-value one one one", "menu 50", "menu 44", "menu 71", "in-read", "review 1"])
    play("count", [f"open {many}", "menu 51", "cmd f", "literal foo", "matches 1000+ matches",
                   "menu 80", "matches 2 of 1000+", "pattern [", "matches Invalid pattern",
                   "pattern "+"x"*2049, "matches Pattern too long", "menu 79"])
    play("tabs", [f"open {note}", f"open {peer}", "tabs geometry",
                  "menu-check 37 1 0 0 Files in This Folder…", "menu-check 194 1 0 0 Show Tab Sidebar",
                  "cmd-control s", "sidebar 180", "menu-check 194 1 0 1 Hide Tab Sidebar",
                  "tabs no-strip 2", "cmd-control s", "sidebar 0", "tabs count 2", "tabs geometry",
                  "cmd J", "to 300 3", "reader-idle", "chrome 0", "tabs name peer.txt", "key 27 0"])
    play("ratios", [f"open {note}", f"open {peer}", "cmd \\", "move-split 38", "ratio 38",
                    "cmd-shift |", "move-stack 62", "stack 62"])
    play("restore", [f"open {note}", f"open {peer}", "menu 92", "ratio 38", "menu 193", "stack 62"])
    (home/"config").write_text("folder-files = false\nautosave = false\n")
    play("folders", [f"open {peer}", "menu-check 37 0 1 0 Files in This Folder…",
                     "menu-check 181 0 1 0 Next File in Folder", "menu-check 182 0 1 0 Previous File in Folder",
                     "menu 51", "menu-check 58 1 0 1 Wrap Source Lines", "menu-check 56 1 0 0 Source Line Numbers",
                     "invoke 58", "invoke 56", "menu-check 58 1 0 0 Wrap Source Lines", "menu-check 56 1 0 1 Source Line Numbers"])
    if failed: sys.exit("\n".join(failed))
    assert peer.read_text()=="one one one" and many.read_text()=="foo "*1002
