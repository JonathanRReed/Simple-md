"""Operate the package from a separate process on the workflow's private X server."""
import os
import subprocess as sp
import time
from PIL import Image
from Xlib import X, display

assert os.environ["SIMPLEMD_XVFB"] == "1"
server = display.Display()


def tool(*args):
    return sp.check_output(["xdotool", *map(str,args)], timeout=5, text=True).strip()


def key(*names):
    tool("key", "--delay", 45, "+".join(names))


def type_text(value):
    tool("type", "--delay", 22, value)


def clipboard(value=None):
    if value is None:
        return sp.check_output(["xclip","-selection","clipboard","-out"],timeout=3).decode()
    sp.run(["xclip","-selection","clipboard","-in"],input=value.encode(),check=True,
           stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=3)


def find(pid):
    try:
        ids=tool("search","--onlyvisible","--pid",pid,"--name","SimpleMD Blood").splitlines()
    except sp.CalledProcessError:
        return None
    for wid in ids:
        if "SimpleMD Blood" in tool("getwindowname",wid):
            return server.create_resource_object("window",int(wid))


def focus(win):
    tool("windowactivate","--sync",win.id)


def active(win):
    return int(tool("getactivewindow"))==win.id


def title(win):
    return tool("getwindowname",win.id)


def size(win):
    geo=win.get_geometry()
    return geo.width,geo.height


def available():
    screen=server.screen()
    return screen.width_in_pixels-32,screen.height_in_pixels-96


def resize(win,w,h):
    tool("windowsize","--sync",win.id,w,h)


def shot(win):
    w,h=size(win)
    data=win.get_image(0,0,w,h,X.ZPixmap,0xffffffff)
    return Image.frombytes("RGB",(w,h),data.data,"raw","BGRX")


def click(win,x,y):
    tool("mousemove","--window",win.id,x,y,"click",1)


def dialog(win):
    child=tool("getactivewindow")
    if int(child)==win.id:
        return None
    if tool("getwindowpid",child)==tool("getwindowpid",win.id):
        return tool("getwindowname",child)


def open_file(win,path):
    assert dialog(win)=="Open",dialog(win)
    key("ctrl","l")
    time.sleep(.2)
    clipboard(str(path))
    key("ctrl","v")
    time.sleep(.35)
    key("Return")
