"""Headless. Build the real menu book against recording AppKit receivers."""
import hashlib
import os
from pathlib import Path
import subprocess
from instrument import candidate

assert os.environ["MAC_SLOT_HELD"]
root = Path(__file__).resolve().parents[2]
app = root/"app"
cache = Path(os.getenv("SIMPLEMD_BLOOD_ROOT", Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror = cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
subprocess.run([app/"alone","check","app"], check=True)
with candidate(mirror) as stage:
    def patch(name, old, new):
        path = stage/"app"/name
        text = path.read_text()
        assert text.count(old)==1, old
        path.write_text(text.replace(old,new))

    # Use the shell's standard menus, then let Blood install its own commands.
    shell = (stage/"pkg/ui/mac/shell_mac.m").read_text()
    start = shell.index("static void build_native_menus(")
    body = shell[start:shell.index("\n}",start)+2]
    native = stage/"app/native"
    (native/"standard.inc").write_text(body.replace("UiAppDelegate *del","id del"))
    patch("native/app.m", "static char HostKey;", '#include "../proof/menu_receivers.inc"\nstatic char HostKey;')
    patch("native/app.m", "NSWorkspace.sharedWorkspace activateFileViewerSelectingURLs:urls",
          "recorder activateFileViewerSelectingURLs:urls")
    patch("native/app.m","static NSWindow *window_of(uint64_t host) {",
          "static NSWindow *window_of(uint64_t host) { if (host==9876) return (id)tabWindow;")
    patch("native/app.m", "NSOpenPanel *p = NSOpenPanel.openPanel;", "NSOpenPanel *p = (id)panel;")
    patch("native/settings.inc","@interface SmSettingsWindow : NSWindow","@interface SmSettingsWindow : TestWindow")
    patch("native/settings.inc","_window = [[SmSettingsWindow alloc]", "_window = (id)[[SmSettingsWindow alloc]")
    with (native/"app.m").open("a") as out:
        out.write('\n#include "../proof/menu_actions.inc"\n')
    patch("native.blood","    fn start(testing:",'    fn menu_probe(step:u32) = "sm_menu_probe"\n    fn start(testing:')
    patch("drive.blood",'        if what=="first-shot" {','''        if what=="detached-menus" {
            Mac.menu_probe(0)
            build_menus(true)
            Mac.menu_probe(1)
            let desk=std.hot.box_take<Desk>(id)
            desk.office.headless=false
            desk.take_orders(mut papers,jobs)
            desk.office.headless=true
            std.hot.box_put<Desk>(id,move desk)
            Mac.menu_probe(2)
            settle(id,mut papers,jobs,news,io)
            continue
        }
        if what=="top-tabs" {
            Mac.menu_probe(3)
            settle(id,mut papers,jobs,news,io)
            Mac.menu_probe(4)
            continue
        }
        if what=="first-shot" {''')
    subprocess.run([root/"bloodw","build","app.main","--release","-o","probe"],cwd=stage,check=True)
    home=stage/"session-proof"
    home.mkdir()
    steps=home/"steps"
    a,b=home/"First.md",home/"Second.md"
    a.write_text("First")
    b.write_text("Second")
    steps.write_text("\n".join([f"open {a}",f"open {b}","sidebar 0","detached-menus","sidebar 180",
        "choices First.md|Second.md","source-bytes Second","menu 108","source-bytes First","resize-tabs 273",
        "sidebar 273","menu 194","sidebar 0","source-bytes First","menu 194","sidebar 273",
        "top-tabs","sidebar 0","source-bytes First","menu 109","source-bytes Second"]))
    run=subprocess.run([stage/"probe","--headless-drive",steps],cwd=stage,env=dict(os.environ,
        HOME=str(home),SIMPLEMD_BLOOD_HOME=str(home/"settings"),SIMPLEMD_BLOOD_EDIT_ONLY=str(home)),
        text=True,capture_output=True,timeout=25)
    print(run.stderr,flush=True)
    assert run.returncode==0 and "Detached menus passed" in run.stderr
