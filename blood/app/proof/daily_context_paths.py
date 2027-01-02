"""Drive context validation and the menu dispatch with a recorded reveal sink."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    folder=root/"inside"
    folder.mkdir()
    alias=root/"alias"
    alias.symlink_to(folder)
    outside=root/"outside.md"
    outside.write_text("Outside")
    (folder/"escape.md").symlink_to(outside)
    (folder/"elsewhere").symlink_to(root)
    (folder/"chapter").mkdir()
    (folder/"file.txt").write_text("Text")
    (folder/"sheet.pdf").write_text("PDF fixture")
    (folder/"sibling.md").write_text("Sibling")
    note=folder/"Home.md"
    note.write_text("# Home\n\n[Here](sibling.md)\n\n![Bad](escape.md)")
    bad=["javascript:alert(1)","data:text/plain,bad","https://invalid.test/%00",outside.as_uri(),"../outside.md",
         "%2e%2e/outside.md","a%2f..%2foutside.md","escape.md","elsewhere/outside.md","//example.test/file.md"]
    for name in [folder,alias]:
        steps=root/"steps"
        steps.write_text("\n".join([f"open {name}/Home.md","no-image","context-target follow #home",
            "context-target follow file.txt",*[f"context-target blocked {url}" for url in bad],
            "context-target show chapter",f"clipboard-is reveal {folder}/chapter",
            "context-target show sheet.pdf",f"clipboard-is reveal {folder}/sheet.pdf",
            "context-target tab sibling.md","source-bytes Sibling","menu 188","at Here"]))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(root/("profile-"+name.name)),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),
            capture_output=True,text=True,timeout=10)
        assert run.returncode==0,run.stderr[-500:]
    print("Context grant, folder alias, blocked URLs and recorded reveal actions passed")

    # Opening an existing note must keep its unsaved text and its editor.
    routes=[(folder,"context-target open sibling.md"),(folder,"at Here\nclick"),(folder,"context-target tab sibling.md"),
            (folder,"menu 35\ntype sibling\nkey 13 0"),(folder,"menu 37\npicker-row sibling.md\nclick"),
            (folder,"menu 194\nat-button Files\nclick\nfolder-choice sibling.md\nclick"),(alias,"at Here\nclick")]
    for i,(opened,action) in enumerate(routes):
        profile=root/f"route-{i}"
        profile.mkdir()
        (profile/"config").write_text("autosave=false\nui-motion=off\n")
        steps.write_text("\n".join([f"open {opened}/sibling.md","menu 51","writing-select 7 7","type Z","menu 50",
            f"open {note}",action,"pane-id 1","source-bytes SiblingZ","tab-count 2","menu 51","menu 54","source-bytes Sibling"]))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),capture_output=True,text=True,timeout=15)
        assert not run.returncode,(opened,action,run.stderr[-500:])
        assert (folder/"sibling.md").read_text()=="Sibling"
