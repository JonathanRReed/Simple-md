"""Compare per-user Open With registrations without changing UserChoice."""
from pathlib import Path
import os
import shutil
import time
import traceback
import winreg as reg
import zipfile

from neighbor import (application, classes, cleanup_stack, program, query_handlers,
                      refresh, registered, suffixes, value, windows_keys, windows_neighbor)

# Use the exact packaged executable. Each query runs in a fresh shell client.
# Check that removal restored the original handler before trying the next layout.
def run():
    assert os.environ["GITHUB_ACTIONS"]=="true" and os.environ["RUNNER_OS"]=="Windows"
    programs=Path(os.environ["LOCALAPPDATA"])/"Programs"
    old=programs/"SimpleMD/SimpleMD.exe"
    app=programs/"SimpleMD Blood/SimpleMD Blood.exe"
    layouts=[
        ("Applications only",{"app"}),
        ("Applications + SupportedTypes",{"app","types"}),
        ("RegisteredApplications + Capabilities",{"caps"}),
        ("Applications + SupportedTypes + Capabilities",{"app","types","caps"}),
        ("Applications + SupportedTypes + OpenWithList",{"app","types","list"}),
        ("OpenWithProgids only",{"progids"}),
        ("OpenWithProgids REG_NONE",{"none"}),
        ("Previous installer: OpenWithProgids + Capabilities",{"progids","caps"}),
    ]
    with windows_neighbor(None) as verify, cleanup_stack() as files:
        app.parent.mkdir()
        files.callback(shutil.rmtree,app.parent)
        with zipfile.ZipFile("build/SimpleMD-Blood-Windows-x64.zip") as archive:
            app.write_bytes(archive.read("SimpleMD Blood/SimpleMD Blood.exe"))
        caps=r"Software\SimpleMD Blood\Capabilities"
        choices=[rf"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\{ext}\UserChoice" for ext in suffixes]
        before=[value(key,"ProgId") for key in choices]
        print("Existing UserChoice values:",dict(zip(suffixes,before)),flush=True)
        command=f'"{app}" --new-window -- "%1"'
        passed=[]
        errors=[]
        for label,parts in layouts:
            try:
                baseline=query_handlers(old,app,"before "+label)
                with windows_keys() as write:
                    if "app" in parts:
                        write(classes+application,"FriendlyAppName","SimpleMD Blood")
                        write(classes+application+r"\shell\open\command","",command)
                    if parts & {"caps","progids","none"}:
                        write(classes+program,"","Markdown document")
                        write(classes+program+r"\shell\open\command","",command)
                    if "caps" in parts:
                        write(caps,"ApplicationName","SimpleMD Blood")
                        write(caps,"ApplicationDescription","Read Markdown and MDX files")
                        write(registered,"SimpleMD Blood",caps)
                    for ext in suffixes:
                        if "types" in parts: write(classes+application+r"\SupportedTypes",ext,"")
                        if "caps" in parts: write(caps+r"\FileAssociations",ext,program)
                        if "list" in parts: write(classes+ext+r"\OpenWithList\SimpleMD Blood.exe","","")
                        if "progids" in parts: write(classes+ext+r"\OpenWithProgids",program,"")
                        if "none" in parts: write(classes+ext+r"\OpenWithProgids",program,b"",reg.REG_NONE)
                    refresh()
                    immediate=query_handlers(old,app,label+" immediately")
                    time.sleep(1)
                    settled=query_handlers(old,app,label+" after 1 second")
                    assert [value(key,"ProgId") for key in choices]==before
                time.sleep(.5)
                after=query_handlers(old,app,"after removal of "+label)
                if baseline!=2 or after!=2:
                    errors.append(label+" did not have an isolated baseline")
                elif 4 in (immediate,settled):
                    errors.append(label+" could not query handlers")
                elif immediate==settled==0:
                    passed.append(label)
            except Exception:
                traceback.print_exc()
                errors.append(label)
        print("Preserved the original and offered Blood for every extension:",passed or "none",flush=True)
        print("Probe errors:",errors or "none",flush=True)
        verify()
        assert not errors and passed

if __name__=="__main__":
    run()
