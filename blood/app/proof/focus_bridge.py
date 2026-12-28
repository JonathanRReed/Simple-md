"""Inspect this app's own native accessibility rows on a detached bridge."""
from pathlib import Path
import hashlib
import os
import subprocess
import tempfile
from instrument import candidate

assert os.getenv("MAC_SLOT_HELD")
root=Path.cwd()
app=root/"app"
project=Path(os.getenv("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))
mirror=project/"cache/alone"/hashlib.sha1(str(app).encode()).hexdigest()[:12]
subprocess.run([app/"alone","check","app"],check=True)
with candidate(mirror) as stage:
    desk=stage/"app/desk.blood"
    original=desk.read_text()
    gate="if !d.office.headless && (p.editor.client == 0"
    assert original.count(gate)==1
    desk.write_text(original.replace(gate,"if (p.editor.client == 0"))
    shell=stage/"pkg/ui/mac/shell_mac.m"
    original=shell.read_text()
    a=original.index("    BORROW_SHELL(s, host);",original.index("uint64_t blood_ui_a11y_update("))
    shell.write_text(original[:a]+r'''
    if (getenv("SIMPLEMD_BLOOD_EDIT_ONLY")) {
        static UiMacA11y *bridge;
        if (!bridge) bridge=ui_mac_a11y_create(NULL,NULL,NULL);
        if (!ui_mac_a11y_update(bridge,nodes,node_count,removed,removed_count,text_bytes,text_len,
                                 focus_id,focus_changed!=0)) return 0;
        NSAccessibilityElement *focus=(__bridge id)ui_mac_a11y_focused_element(bridge);
        if (focus && [focus.accessibilityRole isEqual:NSAccessibilityRowRole]) {
            fprintf(stderr,"selected %d %s\n",focus.isAccessibilitySelected,focus.accessibilityLabel.UTF8String);
        } else fprintf(stderr,"no row\n");
        return 1;
    }
'''+original[a:])
    subprocess.run([root/"bloodw","build","app.main","--release","-o","focus"],cwd=stage,check=True)
    with tempfile.TemporaryDirectory() as tmp:
        home=Path(tmp).resolve()/"session-proof"
        home.mkdir()
        a,b=[home/path for path in ["North.md","South.md"]]
        for note in (a,b):
            note.write_text(note.stem)
        steps=home/"steps"
        steps.write_text(f"open {a}\nopen {b}\nmenu 35\nchoices North.md|South.md\nkey 63233 0\nkey 63232 0\nkey 27 0\n")
        p=subprocess.run([stage/"focus","--headless-drive",steps],capture_output=True,text=True,timeout=12,env=dict(
            os.environ,HOME=str(home),SIMPLEMD_BLOOD_HOME=str(home/"profile"),
            SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_DRAW="cpu"))
        assert not p.returncode,p.stderr[-500:]
        seen=[]
        for line in p.stderr.splitlines():
            if (line=="no row" or line.startswith("selected ")) and (not seen or seen[-1]!=line):
                seen.append(line)
        assert seen[-4:]==["selected 1 North.md","selected 1 South.md","selected 1 North.md","no row"],seen
        print("Detached AppKit focus followed both arrow keys and cleared on Escape.")
