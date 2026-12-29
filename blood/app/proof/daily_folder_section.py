"""A folder disclosure belongs to the sidebar. Failed config changes roll back."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
build=Path(__file__).resolve().parents[2]/"build"
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    notes=root/"Notes"
    notes.mkdir()
    home=root/"profile"
    home.mkdir()
    paths=[notes/(name+".md") for name in ("Harbor","Pier","Bay")]
    for file in paths: file.write_text(file.stem)
    (notes/"Extra").mkdir()
    (notes/".other.md").touch()
    (notes/"image.png").touch()
    config=home/"config"
    steps=root/"steps"
    config.write_bytes("tab-style = sidebar\n".encode("utf-8"))
    def run(*actions):
        steps.write_text("\n".join([f"open {paths[0]}",f"open {paths[1]}","sidebar 180","choices Harbor.md|Pier.md",*actions]))
        result=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),capture_output=True,timeout=12)
        assert not result.returncode,(actions,result.stderr[-400:])
    if "--before" in sys.argv:
        run(f"shot {build}/sidebar-before.png")
        sys.exit()
    rows="folder-section Bay.md|Harbor.md|Pier.md"
    run(rows,f"shot {build}/sidebar-after.png","click","folder-section closed")
    assert "folder-files-collapsed = true" in config.read_text()
    run("folder-section closed","click",rows,"folder-choice Bay.md","click","source-bytes Bay")
    assert "folder-files-collapsed = false" in config.read_text()
    config.write_bytes("tab-style = sidebar\nfolder-files = false\n".encode("utf-8"))
    run("folder-section none")
    full="tab-style = sidebar\n#".ljust(999999,"x")
    config.write_bytes(full.encode("utf-8"))
    run(rows,"click","notice-is Could not save the config.",rows)
    assert config.read_text()==full
    config.write_bytes("tab-style = sidebar\n".encode("utf-8"))
    for i in range(320): (notes/f"Map {i}.md").touch()
    run("folder-choice Open Quickly…","click","type Map 319","choices Map 319.md")
    print("Saved and rejected disclosure changes, files only and folder selection passed")
