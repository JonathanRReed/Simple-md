"""Compare opened and unopened SimpleMD copies on the disposable Mac runner."""
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess as sp
import tempfile
import time
import traceback

from neighbor import (REGISTER, cleanup_stack, launch_flags, launch_original, mac_fixture,
                      mac_runner_only, new_id, old_id, output, suffixes)

ARCHIVE = Path("build/SimpleMD-Blood-macOS-arm64.zip").resolve()
APPS = Path.home()/"Applications"
TYPES = {suffix[1:] for suffix in suffixes}


def observe(probe, note, old, app, stage):
    rows = json.loads(output(probe,note,old,app,"snapshot"))
    print(stage)
    assert rows.keys()==TYPES
    for ext,row in sorted(rows.items()):
        print(f"  .{ext} {row['type']} default={row['default']} first3={row['choices']} "
              f"old={row['old']} Blood={row['new']}")
    return rows


def drive(root, app, route, env):
    """Use identical drive arguments with and without open's foreground request."""
    log = root/"drive.log"
    log.write_text("")
    args = ["--window-drive",root/"steps","--wait",root/"Note.md"]
    if route=="command":
        with log.open("wb") as stream:
            sp.run([root/"simplemd-blood",*args],env=dict(os.environ,**env),
                   stderr=stream,timeout=20,check=True)
    else:
        focus = ["-g"] if route=="background" else []
        output("/usr/bin/open","-n","-W",*focus,"-a",app,"--stderr",log,
               "--env","SIMPLEMD_BLOOD_HOME="+env["SIMPLEMD_BLOOD_HOME"],
               "--env","SIMPLEMD_BLOOD_EDIT_ONLY="+env["SIMPLEMD_BLOOD_EDIT_ONLY"],"--args",*args)
    report = log.read_text(errors="replace")
    if route!="command" and "Drive stopped: active 1" in report:
        return "activation guard fired"
    if "windows " not in report or "FAILED" in report:
        raise RuntimeError(f"{route} could not complete the drive: {report[-500:]}")
    return "completed without activating"


def trial(probe,rank,first,launched):
    label=f"rank={rank} original launched={launched} first={first}"
    print("\n===",label,"===")
    with cleanup_stack() as clean:
        root = Path(clean.enter_context(tempfile.TemporaryDirectory())).resolve()
        install = Path(clean.enter_context(tempfile.TemporaryDirectory(dir=APPS,prefix="Handler trial ")))
        old,app = install/"SimpleMD.app",install/"SimpleMD Blood.app"
        (root/"profile").mkdir()
        env={"SIMPLEMD_BLOOD_HOME":str(root/"profile"),"SIMPLEMD_BLOOD_EDIT_ONLY":str(root)}
        (root/"steps").write_text("say\nmenu 7\nquit?\n")
        note=root/"Note.md"
        note.write_text("Ferry")
        mac_fixture(old,rank)
        output(REGISTER,"-f",old)
        clean.callback(output,REGISTER,"-u",old)
        initial=launch_flags(old,old_id)
        if launched:
            observe(probe,note,old,app,"before first SimpleMD launch")
            launch_original(old,root)
        else:
            assert "launch-disabled" in initial, "Control already counts as launched"
        baseline=observe(probe,note,old,app,"baseline")
        assert all(r["old"] and not r["new"] and r["default"]!="(none)" for r in baseline.values())
        originals={ext for ext,row in baseline.items() if row["default"]==str(old)}
        print("Originally opened directly by SimpleMD:", sorted(originals))
        differences={}
        missing={}

        def compare(stage,installed=True):
            time.sleep(.25)
            rows=observe(probe,note,old,app,stage)
            changed=[ext for ext in TYPES if rows[ext]["default"]!=baseline[ext]["default"]]
            absent=[ext for ext,r in rows.items()
                    if not r["old"] or (installed is not None and r["new"]!=installed)]
            if changed:
                differences[stage]=sorted(changed)
            if absent:
                missing[stage]=sorted(absent)

        def remove():
            if app.exists():
                output(REGISTER,"-u",app)
                shutil.rmtree(app)

        clean.callback(remove)
        sp.run(["ditto","-x","-k",ARCHIVE,install],check=True,timeout=30)
        info=plistlib.loads((app/"Contents/Info.plist").read_bytes())
        assert info["CFBundleIdentifier"]==new_id
        assert all(doc["LSHandlerRank"]=="Alternate" for doc in info["CFBundleDocumentTypes"])
        # The system may discover the copy before registration. Check the
        # defaults either way, then require both Open With entries below.
        compare("unpacked",None)
        output(REGISTER,"-f",app)
        compare("registered")
        launch_flags(app,new_id)
        (root/"simplemd-blood").symlink_to(app/"Contents/MacOS"/info["CFBundleExecutable"])

        def start(route,stage):
            if route=="command":
                print("Command:",drive(root,app,route,env))
            else:
                # Ordinary foreground launch, with a private profile and no drive.
                output("/usr/bin/open","-n","-a",app,"--env","SIMPLEMD_BLOOD_HOME="+env["SIMPLEMD_BLOOD_HOME"],
                       "--env","SIMPLEMD_BLOOD_EDIT_ONLY="+env["SIMPLEMD_BLOOD_EDIT_ONLY"],"--args","--new-window")
                sp.run([probe,note,old,app,"quit-trial"],check=True,timeout=25)
            compare(stage+" "+route)

        start(first,"first launch")
        assert "launch-disabled" not in launch_flags(app,new_id)
        if launched:
            launch_original(old,root)
            compare("SimpleMD reopened")
            for count in range(1,6):
                start(first,f"Blood repeat {count}/5")
        else:
            for route in ("foreground","background"):
                print("Focus control: open",route,"with --window-drive:",drive(root,app,route,env))
                compare("focus control "+route)
        # Finish each trial with the other entry point. In particular, keep
        # the command-only sequence independent of open's activation policy.
        start("open" if first=="command" else "command","other entry point")
        remove()
        compare("removed",False)
        print("RESULT",label,"originals",sorted(originals),"changed",differences,"missing",missing)
        if missing:
            raise AssertionError(f"Open With choices differ: {missing}")
        if launched and differences:
            raise AssertionError(f"The default editor changed: {differences}")
        return originals==TYPES


def main():
    mac_runner_only()
    APPS.mkdir(exist_ok=True)
    failed=[]
    complete=[]
    with tempfile.TemporaryDirectory() as tmp:
        probe=Path(tmp)/"handlers"
        sp.run(["xcrun","swiftc","packaging/handlers.swift","-o",probe],check=True,timeout=120)
        def measure(rank,first,launched):
            try:
                return trial(probe,rank,first,launched)
            except Exception:
                traceback.print_exc()
                failed.append((rank,first,launched))
                return False

        measure("Default","command",False)
        for rank in ("Default","Owner"):
            results=[measure(rank,first,True) for first in ("command","open")]
            if all(results):
                complete.append(rank)
    if failed:
        raise AssertionError(f"Launch trials failed: {failed}")
    if not complete:
        raise AssertionError("Neither rank established SimpleMD as the baseline for all five types")
    print("Launched SimpleMD held every type in both launch orders:",complete)
    with open(os.environ["GITHUB_OUTPUT"],"a") as out:
        print("rank="+complete[0],file=out)


if __name__=="__main__":
    main()
