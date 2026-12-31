"""Generate test-only NSIS installers and stop them at every replacement step."""
from pathlib import Path
import os
import shutil
import subprocess as sp
import sys
import tempfile
import time

fixtures = Path("build/upgrade-check").resolve()
setup_name = "SimpleMD-Blood-Windows-x64-Setup.exe"
native = sys.platform=="win32"


def build():
    fixtures.mkdir(parents=True,exist_ok=True)
    source = Path("windows/setup.nsi").read_text()
    steps = [line.split()[-1] for line in source.splitlines() if line.startswith("  ; checkpoint ")]
    assert len(steps)==len(set(steps)) and {"reader","command","helper","uninstaller","version","committed"}<=set(steps)
    (fixtures/"steps.txt").write_text("\n".join(steps))
    # Only the private copies have a fault switch. Release setup has comments.
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        (stage/"windows").mkdir()
        output = stage/"build"
        output.mkdir()
        script = stage/"windows/setup.nsi"
        plain = "\n".join(line for line in source.splitlines() if not line.startswith("Icon "))
        injected = plain
        for step in steps:
            injected = injected.replace("  ; checkpoint "+step+"\n",f'''  ReadEnvStr $R9 "SMD_STOP"
  StrCmp $R9 "{step}" 0 +3
  SetErrorLevel 77
  Quit
  StrCmp $R9 "fail-{step}" rollback
''')
        for name in ("reader","command","helper","uninstaller"):
            injected = injected.replace("    ; recovery "+name+"\n",f'''    ReadEnvStr $R9 "SMD_STOP"
    StrCmp $R9 "restore-{name}" 0 +3
    SetErrorLevel 77
    Quit
''')
        def cc(*args):
            sp.run(["x86_64-w64-mingw32-gcc","-Os","-s","-Wall","-Werror",*args],check=True)
        cc("-municode","packaging/launch-check.c","-o",fixtures/"check.exe","-lshell32","-lole32","-luuid")
        for rev in (1,2):
            (stage/"THIRD-PARTY.txt").write_text(f"Test notices {rev}")
            script.write_text((plain if rev==1 else injected).replace(
                'Section "Uninstall"',f'Section "Uninstall"\n  DetailPrint "Test version {rev}"'))
            cc(f"-DREADER={rev}0","packaging/launch-check.c","-o",output/"simplemd.exe")
            cc("-municode","-mwindows","windows/user-path.c","-o",output/"user-path.exe")
            # Make the helper and uninstaller bytes distinguishable across upgrades.
            with (output/"user-path.exe").open("ab") as f: f.write(bytes([rev]))
            def package(dest):
                sp.run(["makensis","-V2",f"-DVERSION=0.{rev}.0",script],check=True)
                shutil.copy(output/setup_name,fixtures/dest)
            package(f"v{rev}.exe")
        shutil.copy(output/"simplemd.exe",output/"user-path.exe")
        package("failed-path.exe")


def exercise():
    if native:
        assert os.environ["GITHUB_ACTIONS"]=="true" and os.environ["RUNNER_OS"]=="Windows"
        folder = Path(os.environ["LOCALAPPDATA"])/"Programs/SimpleMD Blood"
        shortcut = Path(os.environ["APPDATA"])/"Microsoft/Windows/Start Menu/Programs/SimpleMD Blood.lnk"
    else:
        assert os.environ["WINEPREFIX"] and os.environ["DISPLAY"]
        sp.run(["wineboot","-i"],check=True)
        def resolve(key):
            path=sp.check_output(["wine","cmd","/c",f"echo %{key}%"],text=True).strip()
            return Path(sp.check_output(["winepath","-u",path],text=True).strip())
        folder = resolve("LOCALAPPDATA")/"Programs/SimpleMD Blood"
        shortcut = resolve("APPDATA")/"Microsoft/Windows/Start Menu/Programs/SimpleMD Blood.lnk"
    assert not folder.exists() and not shortcut.exists()
    def run(exe,stop="",code=0):
        argv = ([] if native else ["wine"])+[fixtures/exe]
        if exe!="check.exe": argv.append("/S")
        p=sp.run(argv,env=dict(os.environ,SMD_STOP=stop or 'none'),capture_output=True,text=True,timeout=45)
        assert p.returncode==code,(exe,stop,p.returncode,p.stdout,p.stderr)
        return p.stdout.strip()
    def snapshot():
        return {f.name:f.read_bytes() for f in [folder/"SimpleMD Blood.exe",folder/"bin/simplemd-blood.exe",
                folder/"user-path.exe",folder/"Uninstall.exe",folder/"THIRD-PARTY.txt",shortcut]}
    def clean():
        assert {str(f.relative_to(folder).as_posix()) for f in folder.rglob("*") if f.is_file()}=={
            "SimpleMD Blood.exe","bin/simplemd-blood.exe","user-path.exe","Uninstall.exe","THIRD-PARTY.txt"}
    def uninstall():
        run(folder/"Uninstall.exe")
        for _ in range(200):
            if not folder.exists() and not shortcut.exists(): return
            time.sleep(.05)
        raise AssertionError("Uninstall left files")
    run("v1.exe")
    assert run("check.exe")=="10 10 0.1.0"
    old=snapshot()
    run("failed-path.exe",code=2)
    assert run("check.exe")=="10 10 0.1.0" and snapshot()==old
    clean()
    uninstall()
    print("Failed Path helper restored all files, shortcut and DisplayVersion. Uninstall passed.",flush=True)
    run("v1.exe")
    old=snapshot()
    run("v2.exe","fail-version",code=2)
    assert run("check.exe")=="10 10 0.1.0" and snapshot()==old
    clean()
    print("Failure after writing the version restored all prior bytes and registration.",flush=True)
    # Recover an installation stopped in the old rename-first sequence.
    (folder/"bin/simplemd-blood.exe").unlink()
    (folder/"SimpleMD Blood.exe").rename(folder/"reader.old")
    run("v2.exe","staged-reader",77)
    assert run("check.exe")=="10 10 0.1.0" and snapshot()==old
    print("Recovered both missing names left by the earlier installer.",flush=True)
    for point in ("reader","command","helper","uninstaller"):
        run("v2.exe","version",77)
        run("v2.exe","restore-"+point,77)
        observed=run("check.exe")
        print("restore-"+point,"shortcut, command, version:",observed,flush=True)
        assert observed==("10 20 0.2.0" if point=="reader" else "10 10 0.2.0")
        run("failed-path.exe",code=2)
        assert run("check.exe")=="10 10 0.1.0" and snapshot()==old
        clean()
    steps=(fixtures/"steps.txt").read_text().splitlines()
    for i,step in enumerate(steps):
        assert run("check.exe")=="10 10 0.1.0"
        run("v2.exe",step,77)
        observed=run("check.exe")
        print(step,"shortcut, command, version:",observed,flush=True)
        expected=("20" if i>=steps.index("reader") else "10",
                  "20" if i>=steps.index("command") else "10",
                  "0.2.0" if i>=steps.index("version") else "0.1.0")
        assert observed==" ".join(expected)
        run("v2.exe")
        assert run("check.exe")=="20 20 0.2.0"
        assert (folder/"THIRD-PARTY.txt").read_text()=="Test notices 2"
        clean()
        run("v1.exe")
    uninstall()
    print("Every interrupted upgrade preserved both launch paths and a retry completed.",flush=True)


if __name__=="__main__":
    if sys.argv[1:]==["build"]: build()
    elif sys.argv[1:]==["test"]: exercise()
    else: raise SystemExit("Use build or test.")
