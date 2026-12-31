"""Use system input and capture only the foreground app's client rectangle."""
import ctypes
from ctypes.wintypes import DWORD, HWND, RECT
import time
from PIL import Image, ImageGrab
import win32api as api
import win32clipboard as board
import win32con as con
import win32gui as gui
import win32process as processes
import win32ui as ui

ctypes.windll.user32.SetProcessDPIAware()


class Keyboard(ctypes.Structure):
    _fields_=[("vk",ctypes.c_ushort),("scan",ctypes.c_ushort),("flags",ctypes.c_ulong),
              ("time",ctypes.c_ulong),("extra",ctypes.c_size_t)]


class Payload(ctypes.Union):
    _fields_=[("key",Keyboard),("mouse",ctypes.c_byte*32)]


class Input(ctypes.Structure):
    _fields_=[("kind",ctypes.c_ulong),("data",Payload)]


def strokes(*names):
    aliases={"ctrl":con.VK_CONTROL,"alt":con.VK_MENU,"comma":0xbc}
    def code(name):
        if name in aliases: return aliases[name]
        return ord(name.upper()) if len(name)==1 else getattr(con,"VK_"+name.upper())
    def event(vk,up):
        flags=con.KEYEVENTF_EXTENDEDKEY if con.VK_PRIOR<=vk<=con.VK_DOWN else 0
        if up: flags|=con.KEYEVENTF_KEYUP
        return Input(1,Payload(key=Keyboard(vk,api.MapVirtualKey(vk,0),flags,0,0)))
    codes=[code(name) for name in names]
    return [event(k,False) for k in codes]+[event(k,True) for k in reversed(codes)]


def submit(batch):
    # Submit the strokes as one ordered batch, checking the OS accepted it.
    events=(Input*len(batch))(*batch)
    sent=ctypes.windll.user32.SendInput(len(batch),events,ctypes.sizeof(Input))
    if sent!=len(batch): raise ctypes.WinError()


def key(*names):
    submit(strokes(*names))


def type_text(value):
    for char in value:
        key(char)
        time.sleep(.014)


def clipboard(value=None):
    for attempt in range(30):
        try:
            board.OpenClipboard()
            break
        except api.error:
            if attempt==29:
                raise
            time.sleep(.01)
    try:
        if value is None:
            return board.GetClipboardData(con.CF_UNICODETEXT).replace("\r\n","\n")
        board.EmptyClipboard()
        board.SetClipboardText(value,con.CF_UNICODETEXT)
    finally:
        board.CloseClipboard()


def busy_copy():
    # Another program has the clipboard open when Copy is pressed.
    board.OpenClipboard()
    try:
        key("ctrl","c")
        time.sleep(.06)
    finally:
        board.CloseClipboard()


def copied(win):
    # The test's own clipboard text has no owner window. The app's copy does.
    return ctypes.windll.user32.GetClipboardOwner()==win


def pid(win):
    return processes.GetWindowThreadProcessId(win)[1]


def find(process):
    win=gui.FindWindow("SimpleMDBlood",None)
    if win and pid(win)==process and gui.IsWindowVisible(win):
        return win


def active(win):
    return gui.GetForegroundWindow()==win


def focus(win):
    if not active(win):
        key("menu")
        gui.SetForegroundWindow(win)


def title(win):
    return gui.GetWindowText(win)


def available():
    bounds=RECT()
    if not ctypes.windll.user32.SystemParametersInfoW(con.SPI_GETWORKAREA,0,ctypes.byref(bounds),0):
        raise ctypes.WinError()
    w,h=bounds.right-bounds.left,bounds.bottom-bounds.top
    print("Work area",w,h,flush=True)
    return w-32,h-72


def size(win):
    return gui.GetClientRect(win)[2:]


def resize(win,w,h):
    # The system menu can wrap or be attached during the initial layout.
    for attempt in range(3):
        left,top,right,bottom=gui.GetWindowRect(win)
        cw,ch=size(win)
        print("Window",left,top,right,bottom,"client",cw,ch,"to",w,h,flush=True)
        gui.SetWindowPos(win,con.HWND_TOP,8,6,w+right-left-cw,h+bottom-top-ch,con.SWP_SHOWWINDOW)
        time.sleep(.18)
        if size(win)==(w,h):
            return


def uncovered(win,area):
    x,y,r,b=area
    return all(gui.WindowFromPoint(gui.ClientToScreen(win,p))==win for p in
               ((x,y),(r-1,y),(x,b-1),(r-1,b-1),((x+r)//2,(y+b)//2)))


def shot(win):
    assert active(win) and not gui.IsIconic(win), "app must be in front"
    x,y=gui.ClientToScreen(win,(0,0))
    w,h=size(win)
    assert x>=0 and y>=0 and x+w<=api.GetSystemMetrics(0) and y+h<=api.GetSystemMetrics(1),(x,y,w,h)
    assert uncovered(win,(1,1,w-1,h-1)), "another window overlaps the reader"
    return ImageGrab.grab((x,y,x+w,y+h)).convert("RGB")


def glance(win,part):
    """A small part of the window as the screen shows it now. Much quicker than a whole picture."""
    left,top,right,bottom=part
    x,y=gui.ClientToScreen(win,(left,top))
    screen=gui.GetDC(0)
    source=ui.CreateDCFromHandle(screen)
    copy=source.CreateCompatibleDC()
    bitmap=ui.CreateBitmap()
    bitmap.CreateCompatibleBitmap(source,right-left,bottom-top)
    copy.SelectObject(bitmap)
    copy.BitBlt((0,0),(right-left,bottom-top),source,(x,y),con.SRCCOPY)
    picture=Image.frombuffer("RGB",(right-left,bottom-top),bitmap.GetBitmapBits(True),"raw","BGRX",0,1).copy()
    copy.DeleteDC()
    gui.DeleteObject(bitmap.GetHandle())
    gui.ReleaseDC(0,screen)
    return picture


def click(win,x,y):
    assert active(win)
    api.SetCursorPos(gui.ClientToScreen(win,(x,y)))
    time.sleep(.045)
    api.mouse_event(con.MOUSEEVENTF_LEFTDOWN,0,0,0,0)
    time.sleep(.04)
    api.mouse_event(con.MOUSEEVENTF_LEFTUP,0,0,0,0)


def dialog(win):
    child=gui.GetForegroundWindow()
    if child and child!=win and pid(child)==pid(win) and gui.GetClassName(child)=="#32770":
        return title(child)


class GuiThreadInfo(ctypes.Structure):
    _fields_=[("size",DWORD),("flags",DWORD),("active",HWND),("focus",HWND),
              ("capture",HWND),("menu",HWND),("move",HWND),("caret",HWND),("rect",RECT)]


def open_file_name(win):
    # The shell can bring Open to the front before File name has keyboard focus.
    info=GuiThreadInfo()
    info.size=ctypes.sizeof(info)
    if not ctypes.windll.user32.GetGUIThreadInfo(0,ctypes.byref(info)):
        return None
    edit=info.focus
    if not edit or info.active!=gui.GetForegroundWindow() or dialog(win)!="Open":
        return None
    if gui.GetClassName(edit)!="Edit" or not gui.IsWindowEnabled(edit) or not gui.IsWindowVisible(edit):
        return None
    # The common dialog uses cmb13 (with a nested Edit) or edt1. Exclude Search.
    control=edit
    while control and control!=info.active:
        if gui.GetDlgCtrlID(control) in (0x047c,0x0480):
            # GetWindowText cannot read another process's edit control.
            text=ctypes.create_unicode_buffer(32768)
            if ctypes.windll.user32.SendMessageTimeoutW(HWND(edit),con.WM_GETTEXT,len(text),text,
                                                       con.SMTO_ABORTIFHUNG,100,None):
                return text.value
            break
        control=gui.GetParent(control)
    return None
