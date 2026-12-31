"""Open an actual note through each packaged command in a disposable profile."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import time
from neighbor import cleanup_stack, linux_neighbor, mac_neighbor, windows_neighbor

win = sys.platform == "win32"
mac = sys.platform == "darwin"
build = Path("build").resolve()
desktop = "com.jonathanrreed.simplemd-blood.desktop"


def run(*args):
    return subprocess.run(args, check=True, timeout=90)


def size(paths):
    # A Windows command is a second name for the same NTFS file.
    return sum({p.stat().st_ino:p.stat().st_size for p in paths if p.is_file() and not p.is_symlink()}.values())


def check(command, archive, paths, notices):
    # The Windows checkout may use CRLF while the packager runs on Linux.
    expected = Path("THIRD-PARTY.txt").read_text(encoding="utf-8")
    assert expected and notices.read_text(encoding="utf-8") == expected, notices
    print(archive.name, "download", archive.stat().st_size, "installed", size(paths), flush=True)
    steps.write_text(f"wait-source\nmenu 332\nclipboard-is licenses {notices.stat().st_size}\nsource-bytes Ferry\nmenu 7\nquit?\n")
    assert b"simplemd-blood " in subprocess.check_output([command, "--version"], timeout=10)
    run(command, "--window-drive", steps, "--wait", note)
    kept()


def kept():
    assert note.read_bytes() == b"Ferry"
    assert config.read_bytes() == b"# Keep this setting\nmode = source\n"
    assert draft.read_bytes() == b"Unfinished"
    for file in old_settings: assert file.read_bytes()==b"old SimpleMD"


def linux():
    verify = linux_neighbor(root,note)
    verify()
    archive = build/"SimpleMD-Blood-Linux-x64.tar.gz"
    package = build/"SimpleMD-Blood-Linux-x64.deb"
    shutil.unpack_archive(archive, root)
    app = root/"simplemd-blood"
    prefix = root/".local"
    command = prefix/"bin/simplemd-blood"
    for folder, path in [(app, app/"bin/simplemd-blood"), (prefix, command)]:
        if folder == prefix:
            run(app/"install")
        entry = folder/"share/applications"/desktop
        run("desktop-file-validate", entry)
        assert "text/markdown;" in entry.read_text()
        assert (folder/"share/icons/hicolor/scalable/apps/simplemd-blood.svg").is_file()
        base = prefix/"lib/simplemd-blood" if folder == prefix else app
        check(path, archive, folder.rglob("*"), base/"THIRD-PARTY.txt")
        if folder == prefix: verify(path,entry)
        else: verify()
    run(prefix/"lib/simplemd-blood/uninstall")
    assert not [p for p in prefix.rglob("*") if p.is_symlink() or (p.is_file() and p.name!="mimeinfo.cache")]
    shutil.rmtree(app)
    verify()
    kept()
    run("sudo", "apt-get", "install", "-y", "--no-install-recommends", package)
    files = [Path(p) for p in subprocess.check_output(["dpkg","-L","simplemd-blood"],text=True).splitlines()]
    files = [p for p in files if p.is_file()]
    assert [p for p in files if p.parent==Path("/usr/bin")]==[Path("/usr/bin/simplemd-blood")]
    assert Path("/usr/share/applications", desktop) in files
    assert Path("/usr/share/icons/hicolor/scalable/apps/simplemd-blood.svg") in files
    check("/usr/bin/simplemd-blood", package, files, Path("/usr/share/doc/simplemd-blood/copyright"))
    verify(Path("/usr/bin/simplemd-blood"),Path("/usr/share/applications",desktop))
    run("sudo", "dpkg", "--purge", "simplemd-blood")
    verify()
    assert not any(p.exists() for p in files)
    assert not (root/".config/mimeapps.list").exists()
    kept()


def windows(verify):
    verify()
    import winreg
    def value(key,name):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key) as k:
                return winreg.QueryValueEx(k,name)
        except FileNotFoundError:
            return None
    def path():
        return value("Environment","Path")
    key = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\com.jonathanrreed.simplemd-blood"
    default = r"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.md\UserChoice"
    before, association = path(), value(default,"ProgId")
    folder = Path(os.environ["LOCALAPPDATA"])/"Programs/SimpleMD Blood"
    shortcut = Path(os.environ["APPDATA"])/"Microsoft/Windows/Start Menu/Programs/SimpleMD Blood.lnk"
    assert not folder.exists() and not shortcut.exists() and not value(key,"InstallLocation")
    archive = build/"SimpleMD-Blood-Windows-x64.zip"
    shutil.unpack_archive(archive,root)
    portable = root/"SimpleMD Blood"
    check(portable/"SimpleMD Blood.exe",archive,portable.rglob("*"),portable/"THIRD-PARTY.txt")
    shutil.rmtree(portable)
    verify()
    setup = build/"SimpleMD-Blood-Windows-x64-Setup.exe"
    def remove():
        if (folder/"Uninstall.exe").exists():
            run(folder/"Uninstall.exe","/S")
            for _ in range(100):
                if not folder.exists(): break
                time.sleep(.1)
    with cleanup_stack() as cleanup:
        cleanup.callback(remove)
        for i in range(2):
            run(setup,"/S")
            assert shortcut.is_file() and Path(value(key,"InstallLocation")[0]) == folder
            assert path()[0].split(";").count(str(folder/"bin")) == 1
            assert value(default,"ProgId") == association
            check(folder/"bin/simplemd-blood.exe",setup,[*folder.rglob("*"),shortcut],folder/"THIRD-PARTY.txt")
            verify(folder/"SimpleMD Blood.exe")
    assert not folder.exists() and not shortcut.exists() and not value(key,"InstallLocation")
    assert before == path() and value(default,"ProgId") == association
    verify()
    kept()


def darwin(app,verify):
    for suffix in ("zip","dmg"):
        archive = build/("SimpleMD-Blood-macOS-arm64."+suffix)
        if suffix=="zip":
            run("ditto","-x","-k",archive,app.parent)
        else:
            mount = root/"volume"
            run("hdiutil","attach","-readonly","-nobrowse","-mountpoint",mount,archive)
            try:
                assert (mount/"Applications").readlink() == Path("/Applications")
                run("ditto",mount/app.name,app)
            finally:
                run("hdiutil","detach",mount)
        run("codesign","--verify","--deep","--strict",app)
        binary = app/"Contents/MacOS/simplemd-blood"
        run(binary,"--install-command",root/"bin")
        command = root/"bin/simplemd-blood"
        assert command.samefile(binary)
        check(command,archive,app.rglob("*"),app/"Contents/Resources/THIRD-PARTY.txt")
        verify(True)
        command.unlink()
        assert set(command.parent.iterdir())=={root/"bin/simplemd"}
        shutil.rmtree(app)
        assert not app.exists() and not command.is_symlink()
        verify()
        kept()


if win or mac:
    assert os.environ.get("GITHUB_ACTIONS")=="true"
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()/"Home Café"
    profile = root/".config/simplemd-blood"
    profile.mkdir(parents=True)
    if not mac: os.environ["HOME"]=str(root)
    os.environ.update(SIMPLEMD_BLOOD_HOME=str(profile),
                      SIMPLEMD_BLOOD_EDIT_ONLY=str(root), XDG_DATA_HOME=str(root/".local/share"))
    cfg = profile/"drafts"
    cfg.mkdir()
    draft = cfg/"retained.txt"
    draft.write_bytes(b"Unfinished")
    config = profile/"config"
    config.write_bytes(b"# Keep this setting\nmode = source\n")
    note = root/"My note.md"
    note.write_bytes(b"Ferry")
    steps = root/"steps"
    old_settings = [root/".config/simplemd/config",root/"Library/Application Support/SimpleMD/Preferences",
                    root/"AppData/Roaming/SimpleMD/Preferences"]
    for file in old_settings:
        file.parent.mkdir(parents=True)
        file.write_bytes(b"old SimpleMD")
    if win:
        with windows_neighbor(note) as verify: windows(verify)
    elif mac:
        with mac_neighbor(root,note) as pair: darwin(*pair)
    else: linux()
    print("Removal kept the note, settings, draft and original SimpleMD registration.")
