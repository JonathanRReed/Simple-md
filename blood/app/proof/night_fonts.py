"""Resolve three roles against a controlled family inventory without overwriting choices."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    note=root/"Trip.md"
    note.write_text("The first ferry leaves at sunrise.")
    for i,(reading,writing,available,expected) in enumerate([
        ("Missing","Missing","Iowan Old Style|Georgia|Menlo|SF Mono","Iowan Old Style|Iowan Old Style|SF Mono"),
        ("Missing","Other","Georgia|Cascadia Mono|Menlo","Georgia|sans|Cascadia Mono"),
        ("New York","New York","Menlo","ui-serif|ui-serif|Menlo"),
        ("Missing","Missing","No such family","serif|serif|mono"),
    ]):
        profile=root/str(i)
        profile.mkdir()
        config=profile/"config"
        raw=f'reading-font-family="{reading}"\nwriting-font-family="{writing}"\ncode-font-family="Missing Code"\nappearance = light\n'
        config.write_text(raw)
        steps=root/"steps"
        steps.write_text(f"open {note}\nresolved-fonts {expected}\nmenu 13\nselection-tint\nmenu 51\nwriting-select 0 3\nselection-tint\nmenu 59\nresolved-fonts {expected}\n")
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],timeout=15,capture_output=True,text=True,env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu",
            SIMPLEMD_BLOOD_TEST_ACCENT="1",SIMPLEMD_BLOOD_TEST_FAMILIES=available))
        assert not run.returncode,(i,run.stderr[-500:])
        assert config.read_text()==raw
    print("Role fallbacks and original family names passed")
