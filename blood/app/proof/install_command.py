"""The installer sees only a disposable prefix. The launchers get an argv recorder."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    if sys.platform != "win32":
        env["PATH"] = "/usr/bin:/bin"
    linux=sys.platform=="linux"
    win=sys.platform=="win32"
    tool="simplemd-blood.exe" if win else "simplemd-blood"
    def install(*args,code=0,binary=exe):
        p=subprocess.run([binary,"--install-command",*args],cwd=root,env=env,text=True,capture_output=True,timeout=5)
        assert p.returncode==code,(p.returncode,p.stderr,p.stdout)
        return p.stderr if code else p.stdout
    local=root/".local/bin"
    if win:
        for folder,args in [(local,[]),(root/"custom bin",["custom bin"]),(root/"Café 夜",["Café 夜"])]:
            dest=folder/tool
            first=install(*args).strip()
            assert first==str(dest),first
            assert dest.read_bytes()==exe.read_bytes()
            if dest.stat().st_dev==exe.stat().st_dev:
                assert dest.samefile(exe)
            assert install(folder).strip()==first
            v1=subprocess.check_output([dest,"--version"],cwd=root,env=env,text=True,timeout=5)
            v2=subprocess.check_output([exe,"--version"],cwd=root,env=env,text=True,timeout=5)
            assert v1==v2,(v1,v2)
            steps=root/"steps"
            steps.write_text("source-bytes Literal")
            for name in ["North & South.md","--wait"]:
                (root/name).write_text("Literal")
                subprocess.run([dest,"--headless-drive",steps,"--",name],cwd=root,env=env,timeout=5,check=True)
            dest.unlink()
            dest.write_text("mine")
            assert "already" in install(folder,code=1) and dest.read_text()=="mine"
            dest.unlink()
            dest.symlink_to("other")
            assert "already" in install(folder,code=1) and os.readlink(dest)=="other"
            assert not (folder/"other").exists()
            (folder/"other").write_text("untouched")
            assert "already" in install(folder,code=1) and os.readlink(dest)=="other"
            assert (folder/"other").read_text()=="untouched"
        print("Default, spaces, Unicode, repeat, unrelated file and literal argument passed on Windows")
        sys.exit(0)
    usr=root/"usr/local/bin"
    brew=root/"opt/homebrew/bin"
    assert install()==f'{local/tool}\nexport PATH="$HOME/.local/bin:$PATH"\n'
    for folder in [usr,brew]:
        folder.mkdir(parents=True)
        assert install(*([folder] if linux else [])).strip()==str(folder/tool)
        if linux: assert install().splitlines()[0]==str(local/tool)
        assert (folder/tool).resolve()==exe
    folder=root/"custom bin"
    dest=folder/tool
    assert install(folder)==install(folder.name)==str(dest)+"\n"
    dest.unlink()
    dest.write_text("mine")
    assert "already" in install(folder,code=1) and dest.read_text()=="mine"
    dest.unlink()
    dest.symlink_to("other")
    assert "already" in install(folder,code=1) and os.readlink(dest)=="other"
    dest.unlink()
    dest.symlink_to(root/("Old/simplemd-blood/bin/simplemd-blood" if linux else "Old/SimpleMD Blood.app/Contents/MacOS/simplemd-blood"))
    install(folder)
    assert dest.resolve()==exe
    relocated=root/(".mount_simplemd" if linux else "AppTranslocation")/tool
    relocated.parent.mkdir()
    shutil.copy2(exe,relocated)
    assert ("unpack" if linux else "Applications") in install(root/"bad",code=1,binary=relocated) and not (root/"bad").exists()
    print("Install order, PATH, spaces, repeat, old link, unrelated entries and relocation passed")
    steps=root/"steps"
    steps.write_text("source-bytes Literal")
    for name in ["file:note.md","simplemd:note.md","--wait"]:
        (root/name).write_text("Literal")
        subprocess.run([dest,"--headless-drive",steps,"--",name],cwd=root,env=env,timeout=6,check=True)
    dest.unlink()
    dest.write_text('#!/bin/sh\nprintf "%s\\0" "$@"\n')
    dest.chmod(0o700)
    env["PATH"]=f'{folder}:/usr/bin:/bin'
    for name in ("alfred","raycast"):
        script=Path(__file__).resolve().parents[1]/"integrations"/name/"open-simplemd-blood.sh"
        for arg in ["--wait","North & South.md#heading","file:3","-","A * [B].md"]:
            data=subprocess.check_output([script,arg],env=env,cwd=root,timeout=3)
            assert data==b"--\0"+arg.encode()+b"\0",(script,arg,data)
    print("Alfred and Raycast passed one literal argument after --")
