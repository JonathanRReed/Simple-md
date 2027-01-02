"""Install an inert older SimpleMD in a disposable test account."""
from contextlib import contextmanager, ExitStack
from pathlib import Path
import os
import json
import plistlib
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time

old_id = "com.jonathanreed.simplemd"
new_id = "com.jonathanrreed.simplemd-blood"
suffixes = (".md", ".markdown", ".mdown", ".mkd", ".mdx")


def output(*args):
    return sp.check_output(args, text=True, timeout=20).strip()


def put(path, text):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(text)
    return path


def unix_command(path):
    path = put(path, "#!/bin/sh\necho SimpleMD\n")
    path.chmod(0o755)
    return path


def verify_cli(old_command, current=None):
    cli = Path(shutil.which("simplemd"))
    assert cli.samefile(old_command)
    assert output(cli) == output(old_command) == "SimpleMD"
    if current:
        assert Path(shutil.which("simplemd-blood")).samefile(current)


def linux_neighbor(root, note):
    legacy = root/"old"
    command = unix_command(legacy/"bin/simplemd")
    app = unix_command(legacy/"bin/simplemd-app")
    os.environ.update(PATH=os.pathsep.join(map(str,[root/".local/bin",command.parent,os.environ["PATH"]])),
                      XDG_CONFIG_HOME=str(root/".config"), XDG_CONFIG_DIRS=str(legacy/"etc"),
                      XDG_DATA_DIRS=f"{legacy}/share:/usr/local/share:/usr/share")
    old = put(legacy/"share/applications/simplemd.desktop",
              f"[Desktop Entry]\nType=Application\nName=SimpleMD\nStartupWMClass={old_id}\n"
              "Exec=simplemd-app -- %F\nMimeType=text/markdown;text/x-markdown;text/mdx;\n")
    defaults = put(legacy/"etc/mimeapps.list","[Default Applications]\n"+
                   "".join(f"{mime}=simplemd.desktop;\n" for mime in ("text/markdown","text/x-markdown","text/mdx")))
    original = defaults.read_bytes(),old.read_bytes()
    output("update-desktop-database",old.parent)

    def verify(binary=None,entry=None):
        verify_cli(command,binary)
        assert original == (defaults.read_bytes(),old.read_bytes())
        assert output(app)=="SimpleMD"
        # Query a fresh GIO process to avoid stale caches after install or removal.
        output("/usr/bin/python3","-c",'''
from gi.repository import Gio
import sys
default=Gio.AppInfo.get_default_for_type("text/markdown",False)
choices={app.get_id() for app in Gio.AppInfo.get_all_for_type("text/markdown")}
assert default and default.get_id()=="simplemd.desktop", (default,choices)
assert "simplemd.desktop" in choices
assert (sys.argv[1] in choices)==(sys.argv[2]=="1"),choices
''',new_id+".desktop",str(int(bool(binary))))
        if entry:
            assert "MimeType=text/markdown;text/x-markdown;text/mdx;" in entry.read_text()
            sp.run(["gio","launch",entry,note],check=True,timeout=10)
            window = output("timeout","12","xdotool","search","--sync","--onlyvisible","--name","My note").splitlines()[0]
            pid = output("xdotool","getwindowpid",window)
            assert Path(f"/proc/{pid}/exe").samefile(binary)
            output("xdotool","windowactivate","--sync",window)
            time.sleep(.3)
            output("xdotool","key","ctrl+q")
            for _ in range(100):
                if not Path(f"/proc/{pid}/exe").exists(): break
                time.sleep(.05)
            assert not Path(f"/proc/{pid}/exe").exists()
    return verify


def original_config():
    return json.loads(Path("../app/package.json").read_text(encoding="utf-8"))["build"]


@contextmanager
def cleanup_stack():
    # A secondary cleanup error must not replace the first failed assertion.
    stack = ExitStack()
    try:
        yield stack
    except BaseException:
        try:
            stack.close()
        except Exception as error:
            print("Additional cleanup error:",repr(error),file=sys.stderr)
        raise
    else:
        stack.close()


REGISTER = "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"


def mac_runner_only():
    if (sys.platform!="darwin" or os.getenv("GITHUB_ACTIONS")!="true"
            or os.getenv("BLOOD_RUNNER")!="github-hosted" or os.getenv("RUNNER_OS")!="macOS"
            or os.getenv("GITHUB_JOB")!="macos-install"):
        raise SystemExit("Requires the disposable GitHub macos-install runner.")


def launch_flags(app, identifier):
    # Match both bundle ID and path. Other trials have the same ID.
    mac_runner_only()
    dump=sp.check_output([REGISTER,"-dump"],timeout=35).decode(errors="replace")
    for block in re.split(r"(?mi)^[ \t]*-{12,}[ \t]*$|(?=^[ \t]*(?:bundle|claim)\s+id:)",dump):
        if identifier not in block or str(app) not in block:
            continue
        fields={}
        for line in block.splitlines():
            key,sep,value=line.partition(":")
            if sep: fields[" ".join(key.lower().split())]=value.strip()
        if fields.get("identifier")!=identifier or fields.get("path","").split(" (0x")[0]!=str(app):
            continue
        flags=fields.get("bundle flags")
        if flags:
            print("Launch Services",app,flags,flush=True)
            return flags
    raise AssertionError(f"No Launch Services flags for {identifier} at {app}")


def launch_original(old, root):
    mac_runner_only()
    log=root/"original.log"
    log.write_text("")
    output("/usr/bin/open","-n","-W","-a",old,"--stderr",log)
    result=log.read_text().strip()
    print(result,flush=True)
    assert "SimpleMD fixture launched" in result,result
    flags=launch_flags(old,old_id)
    if "launch-disabled" in flags:
        time.sleep(1)
        flags=launch_flags(old,old_id)
    assert "launch-disabled" not in flags,flags


def mac_fixture(old, rank):
    mac_runner_only()
    config = original_config()
    assert config["appId"]==old_id
    binary = old/"Contents/MacOS/SimpleMD"
    binary.parent.mkdir(parents=True)
    sp.run(["xcrun","clang","-arch","arm64","-framework","AppKit","-fobjc-arc",
            "packaging/neutral.m","-o",binary],check=True,timeout=90)
    command = unix_command(old/"Contents/Resources/native/simplemd")
    info = plistlib.loads(Path("app/Info.plist").read_bytes())
    info.update(config["mac"]["extendInfo"])
    info.update(CFBundleName="SimpleMD",CFBundleDisplayName="SimpleMD",CFBundleIdentifier=old_id,
                CFBundleExecutable="SimpleMD",LSMinimumSystemVersion=config["mac"]["minimumSystemVersion"],
                CFBundleURLTypes=[dict(CFBundleURLName=old_id,CFBundleURLSchemes=["simplemd"])])
    info.pop("CFBundleIconFile")
    for doc in info["CFBundleDocumentTypes"]:
        doc["LSHandlerRank"]=rank
    (old/"Contents/Info.plist").write_bytes(plistlib.dumps(info))
    output("codesign","--force","--sign","-",old)
    output("codesign","--verify","--strict",old)
    return binary,command,info


@contextmanager
def mac_neighbor(root,note):
    mac_runner_only()
    apps = Path.home()/"Applications"
    apps.mkdir(exist_ok=True)
    probe = root/"handlers"
    sp.run(["xcrun","swiftc","packaging/handlers.swift","-o",probe],check=True,timeout=120)
    # Only switch to a launched fixture after both launch orders proved
    # preservation. Otherwise retain the original unopened Default check.
    launched_rank=os.getenv("BLOOD_LAUNCHED_RANK","")
    assert launched_rank in ("","Default","Owner")
    rank=launched_rank or "Default"
    with cleanup_stack() as cleanup:
        install=Path(cleanup.enter_context(tempfile.TemporaryDirectory(dir=apps,prefix="Install ")))
        # Somebody who keeps both has renamed the older one.
        old=install/"SimpleMD 0.5.app"
        app=install/"SimpleMD.app"
        binary,command,info=mac_fixture(old,rank)
        print("Mac baseline",old,output("file","-b",binary),"rank="+rank,flush=True)
        (root/"bin").mkdir()
        (root/"bin/simplemd").symlink_to(command)
        os.environ["PATH"]=str(root/"bin")+os.pathsep+os.environ["PATH"]
        output(REGISTER,"-f",old)
        cleanup.callback(output,REGISTER,"-u",old)
        if launched_rank:
            launch_original(old,root)
        def handlers(installed):
            return sp.check_output([probe,note,old,app,"1" if installed else "0"],
                                   timeout=40,text=True).strip()
        baseline=handlers(False)
        print("Original handlers, rank="+rank,baseline,flush=True)
        if launched_rank:
            assert baseline.splitlines()==[f"{ext[1:]} {old}" for ext in suffixes],baseline
        def verify(installed=False):
            verify_cli(command,app/"Contents/MacOS/simplemd-blood" if installed else None)
            assert binary.is_file() and plistlib.loads((old/"Contents/Info.plist").read_bytes())==info
            if installed:
                with cleanup_stack() as registration:
                    output(REGISTER,"-f",app)
                    registration.callback(output,REGISTER,"-u",app)
                    assert handlers(True)==baseline, "The default editor changed"
            else:
                assert handlers(False)==baseline, "The default editor changed after removal"
        yield app,verify
        (root/"bin/simplemd").unlink()
        (root/"bin").rmdir()


def windows_open_with(note,kind,exe):
    import ctypes as c
    import winreg
    from ctypes.wintypes import DWORD, HANDLE, LPCWSTR
    sys.path.insert(0,str(Path("windows").resolve()))
    import window_input as ui
    import psutil
    class Execute(c.Structure):
        _fields_ = [("cbSize",DWORD),("mask",DWORD),("hwnd",HANDLE),
                    ("verb",LPCWSTR),("file",LPCWSTR),("args",LPCWSTR),
                    ("directory",LPCWSTR),("show",c.c_int),("instance",HANDLE),
                    ("idList",HANDLE),("kind",LPCWSTR),("key",HANDLE),
                    ("hotKey",DWORD),("icon",HANDLE),("process",HANDLE)]
    # Resolve the advertised Open With program in the merged registry and
    # ask the shell to open the note with that class, keeping the old default.
    # SEE_MASK_CLASSKEY | SEE_MASK_NOCLOSEPROCESS | SEE_MASK_FLAG_NO_UI
    with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,kind) as key:
        request = Execute(cbSize=c.sizeof(Execute), mask=0x443, verb="open",
                          file=str(note), show=1, key=int(key))
        assert c.windll.shell32.ShellExecuteExW(c.byref(request)) and request.process
    handle = HANDLE(request.process)
    try:
        pid = c.windll.kernel32.GetProcessId(handle)
        assert Path(psutil.Process(pid).exe()).samefile(exe)
        for _ in range(160):
            window = ui.find(pid)
            if window and note.stem.lower() in ui.title(window).lower(): break
            time.sleep(.075)
        else: raise AssertionError("Open with did not show the requested note")
        ui.focus(window)
        time.sleep(.3)
        ui.key("ctrl","q")
        assert c.windll.kernel32.WaitForSingleObject(handle,10000)==0
    finally:
        c.windll.kernel32.CloseHandle(handle)


classes = "Software\\Classes\\"
registered = r"Software\RegisteredApplications"
application = r"Applications\SimpleMD Blood.exe"
program = "SimpleMDBlood.Markdown"


def value(path,name=""):
    import winreg as reg
    try:
        with reg.OpenKey(reg.HKEY_CURRENT_USER,path) as key:
            return reg.QueryValueEx(key,name)
    except FileNotFoundError:
        return None


def refresh():
    import ctypes as c
    c.windll.shell32.SHChangeNotify(0x08000000,0,None,None)


@contextmanager
def windows_keys():
    """Restore touched values and delete only empty keys made by this fixture."""
    import winreg as reg
    assert os.environ["GITHUB_ACTIONS"]=="true" and os.environ["RUNNER_OS"]=="Windows"
    hive=reg.HKEY_CURRENT_USER

    def remove_empty(path):
        try:
            with reg.OpenKey(hive,path) as key:
                if reg.QueryInfoKey(key)[:2] != (0,0): return
            reg.DeleteKey(hive,path)
        except FileNotFoundError:
            pass

    with cleanup_stack() as cleanup:
        cleanup.callback(refresh)
        def put_value(path,name,text,kind=reg.REG_SZ):
            current=""
            for piece in path.split("\\"):
                current=current+"\\"+piece if current else piece
                try:
                    reg.OpenKey(hive,current).Close()
                except FileNotFoundError:
                    reg.CreateKey(hive,current).Close()
                    cleanup.callback(remove_empty,current)
            prior=value(path,name)
            key=cleanup.enter_context(reg.OpenKey(hive,path,0,reg.KEY_SET_VALUE))
            if prior is None: cleanup.callback(reg.DeleteValue,key,name)
            else: cleanup.callback(reg.SetValueEx,key,name,0,prior[1],prior[0])
            reg.SetValueEx(key,name,0,kind,text)
        yield put_value


def query_handlers(old,blood,label):
    print(f"\n=== {label} ===",flush=True)
    result=sp.run([Path("build/association-check.exe").resolve(),old,blood],timeout=45)
    if result.returncode not in range(8) or result.returncode & 4:
        print(f"{label}: Windows handler query failed ({result.returncode})",flush=True)
        return 4
    print(f"{label}: original opens directly={not bool(result.returncode&1)}, "
          f"Blood offered for all five types={not bool(result.returncode&2)}",flush=True)
    return result.returncode


@contextmanager
def windows_neighbor(note):
    import winreg as reg
    import ctypes as c
    assert os.environ["GITHUB_ACTIONS"]=="true" and os.environ["RUNNER_OS"]=="Windows"
    old = Path(os.environ["LOCALAPPDATA"])/"Programs/SimpleMD"
    original_settings = Path(os.environ["APPDATA"])/"SimpleMD"
    shortcut = Path(os.environ["APPDATA"])/"Microsoft/Windows/Start Menu/Programs/SimpleMD.lnk"
    assert not any(p.exists() for p in (old,original_settings,shortcut))
    app = old/"SimpleMD.exe"
    command = old/"resources/native/simplemd.exe"
    config = original_config()
    association, = config["win"]["fileAssociations"]
    assert config["appId"]==old_id and not config["nsis"]["perMachine"]
    assert tuple("."+ext for ext in association["ext"])==suffixes
    old_type=association["name"]
    print("Original file class:",old_type,flush=True)

    with cleanup_stack() as cleanup:
        command.parent.mkdir(parents=True)
        cleanup.callback(shutil.rmtree,old)
        for p in (command,app):
            shutil.copy(Path(os.environ["SystemRoot"])/"System32/whoami.exe",p)
        preferences = put(original_settings/"Preferences","Retain my settings")
        cleanup.callback(shutil.rmtree,original_settings)
        put(shortcut,"SimpleMD shortcut")
        cleanup.callback(shortcut.unlink)
        set_value=cleanup.enter_context(windows_keys())
        prior,_ = value("Environment","Path") or ("",reg.REG_EXPAND_SZ)
        set_value("Environment","Path",prior+(";" if prior else "")+str(command.parent),reg.REG_EXPAND_SZ)
        old_uninstall = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"+"\\"+old_id
        set_value(old_uninstall,"InstallLocation",str(old))
        # app-builder-lib 26.15.3 NsisTarget + FileAssociation.nsh APP_ASSOCIATE.
        # The Electron installer uses the association name as its file class.
        set_value(classes+old_type,"",association["description"])
        set_value(classes+old_type+r"\DefaultIcon","",f"{app},0")
        set_value(classes+old_type+r"\shell","","open")
        set_value(classes+old_type+r"\shell\open","","Open with SimpleMD")
        verb=classes+old_type+r"\shell\open\command"
        set_value(verb,"",f'{app} "%1"')
        set_value(classes+r"simplemd\shell\open\command","",f'"{app}" -- "%1"')
        for suffix in suffixes:
            set_value(classes+suffix,"",old_type)
            set_value(classes+suffix+r"\OpenWithProgids",old_type,b"",reg.REG_NONE)
        refresh()
        def verify(exe=None):
            path = value("Environment","Path")[0]
            assert str(command.parent) in path.split(";")
            assert value(old_uninstall,"InstallLocation")[0]==str(old)
            assert value(verb)[0]==f'{app} "%1"'
            assert value(classes+r"simplemd\shell\open\command")[0]==f'"{app}" -- "%1"'
            assert app.exists() and command.exists()
            assert preferences.read_text()=="Retain my settings" and shortcut.read_text()=="SimpleMD shortcut"
            assert not value(registered,"SimpleMD Blood")
            assert Path(shutil.which("simplemd",path=path)).samefile(command)
            assert sp.check_output([command])==sp.check_output([app])
            if exe:
                assert Path(shutil.which("simplemd-blood",path=path)).samefile(exe)
                assert query_handlers(app,exe,"installed SupportedTypes")==0
            for suffix in suffixes:
                assert value(classes+suffix)[0]==old_type
                choices = classes+suffix+r"\OpenWithProgids"
                assert value(choices,old_type)[1]==reg.REG_NONE
                assert value(choices,program) is None
                assert (value(classes+application+r"\SupportedTypes",suffix) is not None)==bool(exe)
                selected = c.create_unicode_buffer(32768)
                length = c.c_ulong(len(selected))
                assert c.windll.shlwapi.AssocQueryStringW(0,2,suffix,"open",selected,c.byref(length))==0
                assert Path(selected.value).samefile(app),(suffix,selected.value)
            open_cmd = value(classes+application+r"\shell\open\command")
            if exe:
                assert open_cmd[0]==f'"{exe}" --new-window -- "%1"'
                windows_open_with(note,application,exe)
            else:
                assert open_cmd is None
        yield verify
