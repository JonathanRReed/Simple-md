"""Exercise the link worker and picker through the headless driver."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()


def drive(text, steps, stdin=False):
    (root/"steps").write_text(steps)
    note = root/"source.md"
    note.write_bytes(text.encode("utf-8"))
    p = subprocess.run([exe, "--headless-drive", root/"steps", "-" if stdin else note],
                       env=env, input=text.encode() if stdin else b"",
                       capture_output=True,timeout=12)
    assert p.returncode == 0, p.stderr[:600]
    return p.stderr.decode()


with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = Path(tmp)
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/home",SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
    drive("# Heading\n[ok](#heading)", "menu 98\nlink-state complete\nchoices")
    drive("# Heading", "link-state disabled", stdin=True)
    for old_draft in (root/".drafts").glob("draft-*.smd") if (root/".drafts").exists() else []:
        old_draft.unlink()
    drive('<a id="foo-1"></a><a id="foo"></a>\n\n# Foo\n\n# Foo\n\n'
          '[author](#foo) [first](#foo-2) [second](#foo-1-1) [broken](#foo-3)',
          "menu 98\nlink-state complete\nchoices #foo-3")
    for i in range(17):
        (root/f"{i}.md").write_text("# Good")
    links = "".join(f"[a]({i}.md#good) " for i in range(16))
    drive(links+"[again](0.md#bad)", "menu 98\nlink-state complete\nchoices 0.md#bad")
    drive(links+"[more](16.md#bad)", "menu 98\nlink-state incomplete\nchoices")
    body = ("é"*63+"\n")*4096
    drive(body, "menu 98\nlink-state complete")
    assert "Over 262,144 characters" in drive(body+"x","menu 98\nsay")
    print("Link limits, collision order, read-only stdin and incomplete results passed")
