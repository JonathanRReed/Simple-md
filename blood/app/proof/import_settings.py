"""Only generated homes. Never supply a user's home to the private import reader."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.getenv("MAC_SLOT_HELD")
pictures=Path("build/pictures").resolve()
pictures.mkdir(exist_ok=True,parents=True)
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()/"import-proof"
    config=home/".config/simplemd/config"
    settings=home/"Library/Application Support/SimpleMD/settings.json"
    if sys.platform=="linux" or sys.platform=="win32":
        settings=home/("SimpleMD/settings.json" if (sys.platform=="win32" or os.getenv("SIMPLEMD_WINE_CLI")) else ".config/SimpleMD/settings.json")
    for file in (config,settings):
        file.parent.mkdir(parents=True)
        (file.parent/"cache").write_text("leave alone")
    note=home/"Trip.md"
    note.write_text("Ferry")
    steps=home/"steps"
    config.write_text("reading-font-size = 25\nlaunch-at-login = true\nremote-images = true\n")
    settings.write_text(json.dumps(dict(theme="dark",recents=[str(note),str(note),"relative","/bad\npath"],shortcut=True,spacePreview=True,peekPrompted=True,width='wide',typeface='sans')))
    def check(name,*actions,exe=sys.argv[1],isolated=False):
        dest=home/name
        env=dict(os.environ,HOME=str(home),SIMPLEMD_BLOOD_HOME=str(dest),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),
                 SIMPLEMD_BLOOD_DRAW="cpu",SMD_USER_DATA=str(dest) if isolated else "")
        steps.write_text("\n".join(actions))
        p=subprocess.run([exe,"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=12)
        assert not p.returncode,(name,p.stderr[-600:])
        return (dest/"config").read_text()
    def original():
        return [(p.stat().st_ino,p.stat().st_mtime_ns,p.read_bytes()) for d in (config.parent,settings.parent) for p in sorted(d.iterdir())]
    before=original()
    dest=home/"accept"
    (dest/"cache").mkdir(parents=True)
    prefs=check("accept","import accept","click","import hidden","login-state 0 0","menu 7","quit?")
    assert "reading-font-size = 25" in prefs and "appearance = dark" in prefs,prefs
    assert "launch-at-login = false" in prefs and "remote-images = false" in prefs
    assert "content-width = 100" in prefs and "reading-font-family = system-ui" in prefs,prefs
    assert "spacePreview" not in prefs and "peekPrompted" not in prefs
    assert "shortcut" not in prefs and not list((dest/"cache").iterdir())
    state=(dest/"state").read_text()
    assert state.count("recent =")==1 and str(note) in state,state
    assert check("accept","import hidden")==prefs
    assert "reading-font-size = 19" in check("skip","import skip","click","import hidden")
    check("skip","import hidden")
    check("blocked","import hidden",isolated=True)
    check("later","import accept","menu 7","quit?")
    assert "reading-font-size = 25" in check("later","import accept","click","menu 7","quit?")
    other=home/"existing"
    other.mkdir()
    (other/"config").write_text("reading-font-size = 23\n")
    (other/"state").write_text(f"recent = 0 0 {home}/Yesterday.md\n")
    assert check("existing","import hidden","menu 7","quit?")=="reading-font-size = 23\n"
    assert "Yesterday.md" in (other/"state").read_text() and str(note) not in (other/"state").read_text()
    assert original()==before
    if len(sys.argv)>2:
        from PIL import Image
        for theme in ("dark","light"):
            for side,exe in zip(("before","after"),(sys.argv[2],sys.argv[1])):
                key=theme+side
                (home/key).mkdir()
                (home/key/"state").write_text("window = 0 0 660 430\n")
                # Keep the import eligible. The private driver can change appearance after launch.
                if side=="before": (home/key/"config").write_text(f"appearance={theme}\n")
                for case,actions in (("import",[]),("default",["handler 1 other"]),("pending",["handler 1 other","offer set","click"])):
                    shot=pictures/f"{case}-{theme}-{side}.png"
                    check(key,"size 660 430",("menu 25" if theme=="dark" else "menu 24"),*actions,f"shot {shot}",exe=exe,isolated=case!="import")
                    assert Image.open(shot).size==(1320,860)
    config.unlink()
    settings.unlink()
    check("absent","import hidden")
    settings.write_text(json.dumps(dict(theme="light")).ljust(1_000_000))
    check("limit","import hidden")
    settings.write_text(settings.read_text()[:-1])
    check("fits","import accept")
    if sys.platform != "win32":
        settings.chmod(0)
        try: check("denied","import hidden")
        finally: settings.chmod(0o600)
    assert settings.stat().st_size==999999
    settings.unlink()
    settings.mkdir()
    check("folder","import hidden")
    print("Import, decline, restart, precedence, caches, isolation, denial and size boundary passed.")
