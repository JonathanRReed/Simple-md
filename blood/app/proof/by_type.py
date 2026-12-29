"""Open a disposable Markdown file via the desktop's association service."""
from contextlib import contextmanager
import ctypes
from pathlib import Path
import os
import subprocess as sp
import sys
import tempfile
import time
import uuid

assert os.environ.get("GITHUB_ACTIONS")=="true"
win=sys.platform=="win32"
port="windows" if win else "linux"
sys.path.insert(0,str(Path(port).resolve()))
import window_input as ui
exe=Path(sys.argv[1]).resolve()


@contextmanager
def association(root):
    if not win:
        data=root/"data"
        apps=data/"applications"
        apps.mkdir(parents=True)
        settings=root/"config"
        settings.mkdir()
        os.environ.update(HOME=str(root),XDG_CONFIG_HOME=str(settings),XDG_DATA_HOME=str(data),
                          PATH=str(exe.parent)+os.pathsep+os.environ["PATH"])
        entry,=(exe.parent.parent/"share/applications").glob("*.desktop")
        (apps/entry.name).write_bytes(entry.read_bytes())
        sp.run(["update-desktop-database",apps],check=True)
        sp.run(["gio","mime","text/markdown",entry.name],check=True)
        yield
        return
    import winreg
    # Register only in this disposable runner account. Do not touch UserChoice.
    prefix=r"Software\Classes"
    kind="SimpleMDBlood.Proof."+uuid.uuid4().hex
    suffix=prefix+r"\.md"
    hive=winreg.HKEY_CURRENT_USER
    try:
        with winreg.OpenKey(hive,suffix):
            existing=True
    except FileNotFoundError:
        existing=False
    try:
        with winreg.CreateKey(hive,suffix) as ext:
            try:
                old=winreg.QueryValueEx(ext,"")
            except FileNotFoundError:
                old=None
            parts=[prefix+"\\"+kind]
            for part in ("shell","open","command"):
                parts.append(parts[-1]+"\\"+part)
            with winreg.CreateKey(hive,parts[-1]) as cmd:
                winreg.SetValueEx(cmd,"",0,winreg.REG_SZ,f'"{exe}" --new-window -- "%1"')
            try:
                winreg.SetValueEx(ext,"",0,winreg.REG_SZ,kind)
                ctypes.windll.shell32.SHChangeNotify(0x08000000,0,None,None)
                path=ctypes.create_unicode_buffer(32768)
                size=ctypes.c_ulong(len(path))
                result=ctypes.windll.shlwapi.AssocQueryStringW(0,2,".md","open",path,ctypes.byref(size))
                assert result==0 and Path(path.value).samefile(exe),"Desktop did not select the test handler"
                yield
            finally:
                if old is None:
                    winreg.DeleteValue(ext,"")
                else:
                    winreg.SetValueEx(ext,"",0,old[1],old[0])
                for name in reversed(parts):
                    winreg.DeleteKey(hive,name)
    finally:
        if not existing:
            winreg.DeleteKey(hive,suffix)
        ctypes.windll.shell32.SHChangeNotify(0x08000000,0,None,None)


with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    note=root/"Daily route.md"
    note.write_text("# Daily route\n\nFollow the river.")
    os.environ.update(SIMPLEMD_BLOOD_HOME=str(root/"home"),SIMPLEMD_BLOOD_SCALE="1")
    with association(root):
        if win:
            os.startfile(note)
        else:
            sp.run(["gio","open",note],check=True,timeout=8)
        end=time.monotonic()+12
        while time.monotonic()<end:
            if win:
                window=ui.gui.FindWindow("SimpleMDBlood",None)
            else:
                try:
                    wid=ui.tool("search","--onlyvisible","--name","Daily route").splitlines()[0]
                    window=ui.server.create_resource_object("window",int(wid))
                except sp.CalledProcessError:
                    window=None
            if window and "daily route" in ui.title(window).lower():
                break
            time.sleep(.08)
        else:
            raise AssertionError("Desktop failed to open the Markdown note")
        ui.focus(window)
        time.sleep(.4)
        ui.key("ctrl","alt","3")
        time.sleep(.45)
        ui.key("ctrl","a")
        time.sleep(.2)
        ui.key("ctrl","c")
        time.sleep(.2)
        assert ui.clipboard()==note.read_text()
        ui.key("ctrl","q")
        time.sleep(.7)
        print("Desktop opened the registered Markdown note with its original text")
