"""Install two genuine portable builds in turn, retaining the same profile."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

assert os.environ.get("GITHUB_ACTIONS")=="true"
win=sys.platform=="win32"
port="windows" if win else "linux"
sys.path.insert(0,str(Path(port).resolve()))
import window_input as ui

archive="SimpleMD-Blood-Windows-x64.zip" if win else "SimpleMD-Blood-Linux-x64.tar.gz"
name="SimpleMD Blood" if win else "simplemd-blood"
binary="SimpleMD Blood.exe" if win else "bin/simplemd-blood"
receipt=Path("build")/(port+"-desktop")/"portable.json"
receipt.parent.mkdir(parents=True,exist_ok=True)
result={"builds":[],"profile":[]}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wait(check):
    until=time.monotonic()+12
    while time.monotonic()<until:
        assert process.poll() is None
        value=check()
        if value:
            return value
        time.sleep(.06)
    raise AssertionError("The installed reader did not become ready")


def files(path):
    return sorted(f.relative_to(path).as_posix() for f in path.rglob("*") if f.is_file() or f.is_symlink())


with tempfile.TemporaryDirectory() as temp:
    root=Path(temp).resolve()
    install=root/"Applications Café"/name
    install.parent.mkdir()
    profile=root/"User"/".config"/"simplemd-blood"
    profile.mkdir(parents=True)
    config=profile/"config"
    config.write_text("# Keep this comment\nappearance = light\nautosave = false\n")
    note=root/"Route.md"
    note.write_bytes(b"# Route\n\nCross at the ferry.")
    note_hash=sha(note)
    exe=install/binary
    command=root/"bin"/("simplemd-blood.exe" if win else "simplemd-blood")
    env=dict(os.environ,HOME=str(root/"User"),SIMPLEMD_BLOOD_HOME=str(profile),
             SIMPLEMD_BLOOD_SCALE="1",GSETTINGS_BACKEND="memory")
    if win: env["USERPROFILE"]=env["HOME"]
    for idx,source in enumerate((Path("build/previous")/archive,Path("build")/archive)):
        stage=root/"unpack"
        shutil.unpack_archive(source,stage)
        assert (stage/name/binary).is_file()
        if idx:
            assert sha(config)==kept
            assert command.samefile(exe)
            command.unlink()
            install.rename(root/"backup")
        (stage/name).rename(install)
        stage.rmdir()
        manifest=files(install)
        print("Installed",idx,sha(exe),flush=True)
        if idx:
            assert sha(exe)!=result["builds"][0]["exe_sha256"]
        version=subprocess.check_output([exe,"--version"],cwd=root,env=env,timeout=8)
        subprocess.run([exe,"--install-command",command.parent],cwd=root,env=env,timeout=8,check=True)
        assert command.samefile(exe)
        assert subprocess.check_output([command,"--version"],cwd=root,env=env,timeout=8)==version
        result["builds"].append(dict(exe_sha256=sha(exe),archive_sha256=sha(source),
                                     version=version.decode().strip(),files=manifest))
        launcher=exe if win else install/"SimpleMD"
        process=subprocess.Popen([launcher,note],cwd=root,env=env)
        try:
            window=wait(lambda:ui.find(process.pid))
            ui.focus(window)
            wait(lambda:"route" in ui.title(window).lower() and ui.active(window))
            ui.resize(window,820,580)
            time.sleep(.4)
            if idx==0:
                assert ui.shot(window).getpixel((24,300))[0]>150
                ui.key("ctrl","comma")
                time.sleep(.35)
                ui.click(window,340,76)
                time.sleep(.4)
                ui.click(window,600,115)
                wait(lambda:"appearance = dark" in config.read_text())
                ui.key("Escape")
                time.sleep(.35)
            assert ui.shot(window).getpixel((24,300))[0]<110
            ui.key("ctrl","q")
            assert process.wait(timeout=8)==0
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)
        assert sha(note)==note_hash
        assert files(install)==manifest
        assert "Keep this comment" in config.read_text()
        if idx:
            assert sha(config)==kept
            shutil.rmtree(root/"backup")
        else:
            kept=sha(config)
    # Remove only package-owned files and directories in the disposable tree.
    assert command.samefile(exe)
    command.unlink()
    command.parent.rmdir()
    for path in manifest:
        (install/path).unlink()
    for folder in sorted(install.rglob("*"),reverse=True):
        folder.rmdir()
    install.rmdir()
    install.parent.rmdir()
    result["profile"]=files(profile)
    assert "config" in result["profile"] and set(result["profile"])<={"config","state","tabs"},result["profile"]
    leftovers=[file for file in files(root) if file!="Route.md" and not (root/file).is_relative_to(profile)]
    print("After removal",result["profile"],"outside profile",leftovers,flush=True)
    assert not leftovers and sha(config)==kept and sha(note)==note_hash
    receipt.write_text(json.dumps(result,indent=2))
