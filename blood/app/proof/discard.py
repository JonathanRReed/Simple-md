"""Run via tools/proofs APP discard.py. APP must have the unlink probe below."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

# Replace the unlink return in smd_remove only in the private instrumented build.
probe = """
    const char *when = getenv("TEST_RETIRE");
    if (!when || !strstr(p,"/.drafts/draft-")) return unlink(p) ? error() : 0;
    if (!strcmp(when,"before")) raise(SIGKILL);
    if (unlink(p)) return error();
    retired = 1;
    if (!strcmp(when,"removed")) raise(SIGKILL);
    return 0;
"""
after = """
    if (retired && getenv("TEST_RETIRE") && !strcmp(getenv("TEST_RETIRE"),"synced") &&
        strstr(p,"/.drafts") && !rc) raise(SIGKILL);
"""

def install(stage):
    source = stage/"pkg/store/native/files.c"
    code = source.read_text()
    begin = code.index("int smd_remove(")
    remove = code.index("    return staged_end(p, unlink(p) ? error() : 0);",begin)
    sync = code.index("    return rc;",code.index("int smd_sync(",remove))
    source.write_text("#include <signal.h>\n#include <stdlib.h>\n#include <string.h>\n"
                      +code[:begin]+"static _Atomic int retired;\n"+code[begin:remove]+probe
                      +code[code.index("\n",remove):sync]+after+code[sync:])

def check(exe, moment):
    with tempfile.TemporaryDirectory(dir=Path.cwd()/"build") as tmp:
        root = Path(tmp)/"session-proof"
        root.mkdir(mode=0o700)
        profile = root/"profile"
        profile.mkdir()
        (profile/"config").write_text("autosave = false\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
        steps = root/"steps"
        for name in ("keep","drop"):
            (root/f"{name}.md").write_text(name)
        steps.write_text(f"""open {root}/keep.md
menu 51
commit first
open {root}/drop.md
menu 51
commit last
panel discard
close
""")
        child = subprocess.run([exe,"--window-drive",steps],env=dict(env,TEST_RETIRE=moment),timeout=12)
        assert child.returncode == -signal.SIGKILL, (moment,child.returncode)
        drafts = []
        for log in (root/".drafts").glob("draft-*.smd"):
            # Recover each log in isolation using the real reader.
            dest = root/"log"
            dest.mkdir(mode=0o700,exist_ok=True)
            item = dest/log.name
            log.rename(item)
            drafts.append(subprocess.check_output([exe,"--journal-read"],env=env,timeout=6))
            item.unlink()
        expected = [b"firstkeep"] + ([b"lastdrop"] if moment == "before" else [])
        assert sorted(drafts) == expected, (moment,drafts)
        for name in ("keep","drop"):
            assert (root/f"{name}.md").read_text() == name

if __name__ == "__main__":
    assert os.environ["MAC_SLOT_HELD"]
    for when in ("before","removed","synced"):
        check(sys.argv[1],when)
