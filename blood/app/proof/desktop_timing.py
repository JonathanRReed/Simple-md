"""Time launch to visible heading and OS key dispatch to changed Source text."""
from pathlib import Path
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time

import psutil
from PIL import Image, ImageChops

assert os.environ.get("GITHUB_ACTIONS")=="true"
win=sys.platform=="win32"
port="windows" if win else "linux"
sys.path.insert(0,str(Path(port).resolve()))
import window_input as ui

exe=Path(sys.argv[1]).resolve()
out=Path("build")/(port+"-desktop")/"timing.json"
out.parent.mkdir(exist_ok=True,parents=True)
raw="# Night ferry\n\n"+"The last ferry leaves North Pier at eight.\n\n"*60
clock=time.perf_counter_ns
data=dict(commit=os.environ["GITHUB_SHA"],system=platform.platform(),cpus=os.cpu_count(),
          bytes=len(raw.encode()),clock="milliseconds",scale=1,starts=[],keys=[],load=[])


def load():
    # A new sample covers the elapsed interval since the previous one.
    data["load"].append(dict(cpu_percent=psutil.cpu_percent(),
                             load_1m=None if win else os.getloadavg()[0]))


def summary(values):
    return dict(median=round(statistics.median(values),3),
                p95=sorted(values)[math.ceil(.95*len(values))-1])


if win:
    import win32ui
    def locate(pid):
        ids=[]
        def collect(handle,_):
            if ui.gui.IsWindowVisible(handle) and ui.gui.GetClassName(handle)=="SimpleMDBlood" and ui.pid(handle)==pid:
                ids.append(handle)
        ui.gui.EnumWindows(collect,None)
        return ids[0] if ids else None
    def send_x():
        scan=ui.api.MapVirtualKey(88,0)
        ui.api.keybd_event(88,scan,0,0)
        ui.api.keybd_event(88,scan,ui.con.KEYEVENTF_KEYUP,0)
    def capture(window):
        # Sample the visible client DC, excluding title bar, caret in the
        # Find field and all other windows. Do not ask the app to repaint.
        origin=ui.gui.ClientToScreen(window,(20,42))
        handle=ui.gui.GetDC(0)
        src=win32ui.CreateDCFromHandle(handle)
        dest=src.CreateCompatibleDC()
        image=win32ui.CreateBitmap()
        image.CreateCompatibleBitmap(src,630,112)
        old=dest.SelectObject(image)
        try:
            dest.BitBlt((0,0),(630,112),src,origin,ui.con.SRCCOPY)
            pixels=image.GetBitmapBits(True)
        finally:
            if old: dest.SelectObject(old)
            dest.DeleteDC()
            ui.gui.DeleteObject(image.GetHandle())
            ui.gui.ReleaseDC(0,handle)
        return Image.frombytes("RGB",(630,112),pixels,"raw","BGRX").getchannel("R")
else:
    from Xlib import X, Xatom, error
    from Xlib.ext import xtest
    server=ui.server
    root=server.screen().root
    clients=server.intern_atom("_NET_CLIENT_LIST")
    pid_key=server.intern_atom("_NET_WM_PID")
    x=server.keysym_to_keycode(ord("x"))
    def locate(pid):
        entries=root.get_full_property(clients,Xatom.WINDOW)
        for wid in entries.value if entries else []:
            window=server.create_resource_object("window",int(wid))
            try:
                prop=window.get_full_property(pid_key,Xatom.CARDINAL)
                if prop and prop.value[0]==pid and window.get_attributes().map_state==X.IsViewable:
                    return window
            except error.BadWindow:
                continue
    def send_x():
        xtest.fake_input(server,X.KeyPress,x)
        xtest.fake_input(server,X.KeyRelease,x)
        server.flush()
    def capture(window):
        pixels=window.get_image(20,75,630,112,X.ZPixmap,0xffffffff).data
        return Image.frombytes("RGB",(630,112),pixels,"raw","BGRX").getchannel("R")


def launch(profile):
    profile.mkdir()
    (profile/"config").write_text("appearance = light\nautosave = false\nui-motion = off\n")
    env=dict(os.environ,HOME=str(profile),SIMPLEMD_BLOOD_HOME=str(profile),
             SIMPLEMD_BLOOD_SCALE="1",LANG="C.UTF-8")
    # Use the same placement in every trial. Windows otherwise cascades
    # the default position farther down the desktop on successive launches.
    (profile/"state").write_text("window = 8 6 820 580\n")
    if win: env["SIMPLEMD_WINE_TIMING"]="1"
    log=profile/"trace"
    with log.open("w") as output:
        start=clock()
        proc=subprocess.Popen([exe,path],env=env,cwd=profile,stderr=output)
    try:
        window=None
        hist=None
        while clock()-start<15_000_000_000:
            assert proc.poll() is None,proc.returncode
            if window is None:
                window=locate(proc.pid)
                if window is not None and win:
                    # A runner console can overlap a foreground window even
                    # while the reader owns the keyboard. Keep the measured
                    # client above it and check the sampled area belongs to it.
                    ui.gui.SetWindowPos(window,ui.con.HWND_TOPMOST,0,0,0,0,
                                        ui.con.SWP_NOMOVE|ui.con.SWP_NOSIZE|ui.con.SWP_NOACTIVATE)
                    if not ui.active(window): ui.focus(window)
            if window is not None:
                if win and not ui.uncovered(window,(20,42,650,154)):
                    time.sleep(.005)
                    continue
                pixels=capture(window)
                end=clock()
                hist=pixels.histogram()
                if sum(hist[:115])>500 and sum(hist[210:])>20000:
                    title=ui.title(window)
                    if "night ferry" in title.lower():
                        return proc,window,round((end-start)/1e6,3)
            time.sleep(.002)
        if window is not None:
            print("Window",ui.title(window),ui.size(window),"active",ui.active(window),flush=True)
            if win:
                print("Bounds",ui.gui.GetWindowRect(window),"uncovered",ui.uncovered(window,(20,42,650,154)),
                      "observed pixels",(sum(hist[:115]),sum(hist[210:])) if hist else None,flush=True)
                print(log.read_text(errors="replace")[-600:],flush=True)
        raise AssertionError(("No visible heading",window))
    except BaseException:
        proc.kill()
        proc.wait(timeout=6)
        raise


with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp).resolve()
    path=folder/"Night ferry.md"
    path.write_bytes(raw.encode())
    psutil.cpu_percent()
    time.sleep(.5)
    load()
    for i in range(20):
        proc,window,elapsed=launch(folder/str(i))
        try:
            data["starts"].append(elapsed)
            load()
            print("Start",i+1,elapsed,data["load"][-1],flush=True)
            ui.focus(window)
            time.sleep(.12)
            ui.key("ctrl","q")
            assert proc.wait(timeout=6)==0
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=6)
    for trial in range(3):
        proc,window,_=launch(folder/f"typing{trial}")
        try:
            ui.focus(window)
            time.sleep(.3)
            ui.key("ctrl","alt","3")
            time.sleep(.45)
            ui.key("ctrl","Home")
            time.sleep(.3)
            assert ui.active(window)
            load()
            samples=[]
            for index in range(40):
                if win: assert ui.uncovered(window,(20,42,650,154))
                before=capture(window)
                start=clock()
                send_x()
                while True:
                    after=capture(window)
                    end=clock()
                    diff=ImageChops.difference(before,after)
                    bounds=diff.getbbox()
                    # A solitary blinking caret cannot satisfy both tests.
                    if bounds and bounds[2]-bounds[0]>=6 and sum(diff.histogram()[24:])>=28:
                        samples.append(round((end-start)/1e6,3))
                        break
                    assert end-start<3_000_000_000,(trial,index)
            load()
            ui.key("ctrl","a")
            time.sleep(.2)
            ui.key("ctrl","c")
            time.sleep(.2)
            assert ui.clipboard()=="x"*40+raw
            data["keys"].append(samples)
            print("Keys",trial+1,summary(samples),data["load"][-1],flush=True)
        finally:
            # The generated text remains in memory. No save or close dialog
            # runs between samples, and no process survives its trial.
            proc.kill()
            proc.wait(timeout=6)
        assert path.read_bytes()==raw.encode()
    data["launch_ms"]=summary(data["starts"])
    data["typing_ms"]=summary([value for trial in data["keys"] for value in trial])
    data["cpu_percent"]=summary([entry["cpu_percent"] for entry in data["load"]])
    out.write_text(json.dumps(data,indent=2))
    print("Launch",data["launch_ms"],"typing",data["typing_ms"],"CPU",data["cpu_percent"])
