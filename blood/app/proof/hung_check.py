"""A disk stops answering while the app compares a saved file. Save As still works, and
quitting ends the process. `build` makes a disposable app with such a disk, `run` uses it.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from instrument import candidate

assert os.environ["MAC_SLOT_HELD"]
root = Path(__file__).resolve().parents[2]
app = root/"app"
exe = root/"build/hung"
if sys.argv[1] == "build":
    subprocess.run([app/"alone", "check", "app"], check=True)
    cache = Path(os.getenv("SIMPLEMD_BLOOD_ROOT", Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
    with candidate(cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]) as stage:
        linux = sys.platform=="linux"
        p = stage/"pkg/store/native"/("linux.c" if linux else "files.c")
        main = "getpid()==gettid()" if linux else "pthread_main_np()"
        code = p.read_text()
        head = "int smd_reader(const char *s, size_t n, int follow, Identity *id, char *target, size_t cap) {\n"
        assert code.count(head) == 1
        p.write_text("#define _GNU_SOURCE\n#include <pthread.h>\n#include <unistd.h>\n#include <stdio.h>\n#include <stdlib.h>\n"+code.replace(head, head+f"""    if (!({main}) && n > 7 && !memcmp(s+n-7,"note.md",7) && !access(getenv("HUNG"),F_OK)) {{
        fprintf(stderr,"disk hangs\\n");
        sleep(60);
    }}
"""))
        subprocess.run([root/"bloodw", "build", "app.main", "--release", "-o", exe], cwd=stage, check=True)
    sys.exit()

with tempfile.TemporaryDirectory(dir=root/"build") as tmp:
    box = Path(tmp).resolve()
    (box/"home").mkdir()
    (box/"home/config").write_text("autosave = false\n")
    note = box/"note.md"
    note.write_text("base\n")
    (box/"steps").write_text(f"open {note}\nmenu 51\ntype X\nmenu 52\nreader-idle\nsay\nwait-for-writer\n"
                             "reader-idle\nreader-idle\nreader-idle\nreader-idle\nsay\nmenu 7\nquit?\n")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(box/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(box), HUNG=str(box/"hold"))
    start = time.monotonic()
    with subprocess.Popen([exe, "--headless-drive", box/"steps"], env=env, stderr=subprocess.PIPE, text=True) as child:
        out = []
        for line in child.stderr:
            out.append(line)
            if line.startswith("windows ") and not (box/".writer-done").exists():
                assert note.read_text() == "Xbase\n"
                (box/"hold").touch()
                # The same words, written again by another program.
                (box/"again").write_text("Xbase\n")
                (box/"again").rename(note)
                (box/".writer-done").touch()
        code = child.wait(timeout=50)
    print(code, round(time.monotonic()-start, 1), "s", "".join(out))
    assert "disk hangs" in "".join(out), "the check never reached the disk"
    assert code == 0 and "FAILED" not in "".join(out) and time.monotonic()-start < 45
    assert note.read_text() == "Xbase\n"
