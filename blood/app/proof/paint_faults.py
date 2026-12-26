"""Inject a single failure per process into the editor measurement copy."""
import os
from pathlib import Path
import subprocess
import tempfile

allocations = {"list":"realloc(list,", "history":"realloc(old->items,", "pixels":"realloc(pixels,",
               "reference":"calloc(1,size)", "scratch":"realloc(work,", "glyphs":"calloc(letters.capacity,"}


def install(stage):
    src = stage/"pkg/ui/mac/paint.inc"
    text = src.read_text()
    for name,call in allocations.items():
        assert text.count(call)==1
        text = text.replace(call,f'fail_once("{name}") ? NULL : '+call)
    src.write_text('''static bool fail_once(const char *name) {
    static bool failed;
    const char *want=getenv("SMD_FAIL");
    if (failed || !want || strcmp(want,name)) return false;
    failed=true;
    fprintf(stderr,"failed %s\\n",name);
    return true;
}
'''+text)


def run(exe):
    for name in allocations:
        with tempfile.TemporaryDirectory(dir=exe.parent) as folder:
            root=Path(folder)/"session-proof"
            root.mkdir()
            env=dict(os.environ,SIMPLEMD_BLOOD_DRAW="cpu",SIMPLEMD_BLOOD_HOME=folder+"/prefs",
                     SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SMD_FAIL=name,SMD_CHECK_PAINT="1")
            note=root/"note.md"
            note.write_bytes(b"old\r\n")
            steps=root/"steps"
            steps.write_text(f"open {note}\nmenu 51\ntype New text.\nmenu 52\nmenu 7\nquit?\n")
            p=subprocess.run([exe,"--headless-drive",steps],env=env,text=True,capture_output=True,timeout=15)
            assert p.returncode==0 and f"failed {name}" in p.stderr,p.stderr
            assert note.read_bytes()==b"New text.old\r\n",(name,note.read_bytes(),p.stderr)
            print("recovered",name,flush=True)
