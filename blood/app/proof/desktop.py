"""Drive a packaged window on an isolated runner using only desktop input."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from PIL import ImageChops

assert os.environ.get("GITHUB_ACTIONS")=="true"
win = sys.platform=="win32"
port = "windows" if win else "linux"
sys.path.insert(0,str(Path(port).resolve()))
import window_input as ui

exe = Path(sys.argv[1]).resolve()
out = Path("build")/(port+"-desktop")
out.mkdir(exist_ok=True,parents=True)
note = """# The night ferry

The last boat leaves **North Pier** at eight. Take the path by the old mill and look for the blue gate.

## At the landing

- [x] Pick up the tickets
- [ ] Pack a light for the walk back
- [ ] Check the tide chart

> The bell rings twice before the ferry leaves. You can hear it from the bridge.

## Crossings

| Stop | Outward | Return |
| --- | ---: | ---: |
| North Pier | 18:30 | 20:10 |
| Birch Island | 18:55 | 19:45 |
| West Bank | 19:10 | 19:30 |

## Field notes

At low tide you can see the old ferry steps. In June the swifts nest under the eaves.
"""


def wait(fn,limit=8):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        assert proc.poll() is None, ("unexpected exit", proc.returncode)
        value=fn()
        if value:
            return value
        time.sleep(.04)
    raise AssertionError("No response during "+stage)


def key(*keys):
    ui.key(*keys)
    time.sleep(.19)


def click(x,y):
    ui.click(window,round(x*scale),round(y*scale))
    time.sleep(.25)


def picture(label, ready=None):
    global stage
    stage=label
    wait(lambda: ui.active(window))
    def capture():
        frame=ui.shot(window)
        return frame if ready is None or ready(frame) else None
    frame=wait(capture,3)
    frame.save(folder/(label+".png"))
    # Require actual text strokes below the toolbar, not just a painted background.
    body=frame.crop((0,round(80*scale),frame.width,frame.height)).convert("L")
    hist=body.histogram()
    ink=min(sum(hist[:110]),sum(hist[146:]))
    print(label,frame.size,"contrast pixels",ink,flush=True)
    assert ink>350, (label,ink)
    return frame


def difference(before,after):
    assert before.size==after.size
    return sum(ImageChops.difference(before,after).convert("L").histogram()[22:])


def changed(before,after,minimum):
    count=difference(before,after)
    assert count>minimum, (stage,"changed",count)


def steady(part):
    """Ask Windows for one repaint after another. The controls must never be missing from the screen."""
    global stage
    stage="steady controls"
    asking=True
    def ask():
        while asking:
            ui.gui.InvalidateRect(window,None,False)
            time.sleep(.001)
    first=ui.glance(window,part)
    looks=missing=0
    thread=threading.Thread(target=ask)
    thread.start()
    try:
        end=time.monotonic()+12
        while time.monotonic()<end:
            looks+=1
            missing+=sum(ImageChops.difference(first,ui.glance(window,part)).convert("L").histogram()[22:])>200
    finally:
        asking=False
        thread.join()
    print("Controls missing in",missing,"of",looks,"looks",flush=True)
    assert looks>=200 and not missing, (stage,missing,looks)


def edit_text(expected,busy=False):
    ui.clipboard("pending")
    key("ctrl","a")
    if busy and win:
        ui.busy_copy()
        time.sleep(.19)
    else:
        key("ctrl","c")
    if win and not ui.copied(window):
        # Each key is sent once: a late copy is measured, a lost one still fails below.
        sent=time.monotonic()
        while not ui.copied(window) and time.monotonic()<sent+5:
            time.sleep(.02)
        print("Copy arrived" if ui.copied(window) else "No copy after",
              round((time.monotonic()-sent)*1000),"ms late during",stage,flush=True)
    text=ui.clipboard()
    assert text==expected,(stage,len(text),text[:48])
    key("ctrl","Home")


def mode(index,label,before=None):
    # Pick the actual toolbar button. A narrow window, or one file whose name
    # needs the room, folds the buttons into a menu: use the shortcut there.
    shown=width>=680 and two_files
    if shown:
        click(width-386+[25,100,200,282][index],16 if win else 48)
    else:
        key("ctrl","alt",str(index))
    def selected(frame):
        if not shown:
            # No button shows the choice here. Wait for the page itself; a view that never comes still fails.
            return before is None or difference(before,frame)>2500
        y=(7 if win else 39)*scale
        values=[sum(frame.getpixel((round((width-386+x)*scale),round(y)))) for x in (4,54,154,254)]
        others=[v for i,v in enumerate(values) if i!=index]
        return max(others)-min(others)<12 and abs(values[index]-others[0])>12
    return picture(label,selected)


def exercise(path,second,config,log):
    global stage,window,width,height,two_files
    stage="launch"
    two_files=False
    window=wait(lambda: ui.find(proc.pid),15)
    ui.focus(window)
    wait(lambda: ui.active(window))
    mw,mh=ui.available()
    if not win and scale==2:
        # Openbox puts the decorations in the parent of the client window.
        def fits():
            frame=window.query_tree().parent.get_geometry()
            screen=ui.server.screen()
            return (0<=frame.x<=screen.width_in_pixels-frame.width and
                    0<=frame.y<=screen.height_in_pixels-frame.height)
        wait(fits)
    width=min(860,int(mw/scale)//2*2)
    height=min(700,int(mh/scale)//2*2)
    assert width>=420 and height>=320,(width,height)
    target=(round(width*scale),round(height*scale))
    if win:
        wait(lambda: "night ferry" in ui.title(window).lower())
    print("Initial client",ui.size(window),"requested scale",scale,flush=True)
    if win or ui.size(window)!=target:
        ui.resize(window,*target)
        print("Resized client",ui.size(window),"target",target,flush=True)
        wait(lambda: ui.size(window)==target)
    first=time.monotonic()
    samples=0
    while time.monotonic()-first<6:
        image=ui.shot(window)
        samples+=1
        area=image.crop((0,round(85*scale),image.width,image.height)).convert("L")
        if sum(area.histogram()[:110])>600 and sum(area.histogram()[180:])>600:
            break
        if samples==1:
            image.save(folder/"startup.png")
        time.sleep(.015)
    print("Samples to content",samples,round((time.monotonic()-first)*1000),"ms",flush=True)
    wait(lambda: "night ferry" in ui.title(window).lower())
    time.sleep(.35)
    read=picture("01-light")
    assert read.getpixel((round(24*scale),round(height*.65*scale)))[0]>160
    source=mode(3,"02-source",read)
    changed(read,source,3000)
    if win and scale in (1,1.5):
        key("ctrl","f")
        ui.type_text("ferry")
        time.sleep(.4)
        search=picture("02-source-find")
        # Require the editor toolbar to change even if the caret or selection moves.
        top=(0,round(32*scale),source.width,round(72*scale))
        changed(source.crop(top),search.crop(top),500)
        steady((round(source.width*.55),round(36*scale),source.width-2,round(66*scale)))
        key("Escape")
    key("ctrl","Home")
    ui.type_text("draft")
    time.sleep(.24)
    edited=picture("03-typed",lambda frame: difference(source,frame)>90)
    changed(source,edited,90)
    edit_text("draft"+note)
    key("ctrl","z")
    picture("04-undo")
    edit_text(note)
    live=mode(1,"05-live",source)
    changed(source,live,2500)
    side=mode(2,"06-side",live)
    changed(live,side,2500)
    changed(side,mode(0,"07-read",side),2500)

    stage="Open dialog"
    ui.key("ctrl","o")
    deadline=time.monotonic()+8
    wait(lambda: ui.dialog(window) is not None)
    if win:
        stage="Open dialog file name focus"
        wait(lambda: ui.open_file_name(window) is not None,deadline-time.monotonic())
        ui.clipboard(str(second))
        ui.key("ctrl","a")
        ui.key("ctrl","v")
        stage="Open dialog pasted path"
        wait(lambda: ui.open_file_name(window)==str(second),deadline-time.monotonic())
        ui.key("Return")
    else:
        time.sleep(.45)
        ui.open_file(window,second)
    stage="Island map after Open"
    wait(lambda: ui.active(window) and "island map" in ui.title(window).lower())
    picture("08-opened")
    two_files=True
    click(54,16 if win else 48)
    wait(lambda: "night ferry" in ui.title(window).lower())
    tabs=picture("09-tabs")
    key("ctrl","f")
    ui.type_text("ferry")
    time.sleep(.4)
    found=picture("10-find")
    changed(tabs,found,1200)
    key("Return")
    advanced=picture("11-next-match")
    # Find changes the number and moves the highlight. When both matches
    # fit, the viewport stays still and the two highlight colours are close.
    diff=ImageChops.difference(found,advanced).convert("L")
    top=round((72 if win else 106)*scale)
    bar=diff.crop((round((width-256)*scale),top-round(40*scale),diff.width,top))
    page=diff.crop((0,top,diff.width,diff.height))
    assert sum(bar.histogram()[22:])>5 and sum(page.histogram()[3:])>100, "Find did not advance"
    key("Escape")
    key("ctrl","comma")
    settings=picture("12-settings")
    changed(tabs,settings,5000)
    step=max(18,min(35,(height-62)//12))
    top=max(6,(height-48-step*12)//2)
    left=(width-min(440,width-24))//2
    click(left+150,top+20)
    changed(settings,picture("13-appearance"),2000)
    click(width-left-30,top+40+step//2)
    wait(lambda: "appearance = dark" in config.read_text())
    picture("14-dark-settings")
    key("Escape")
    dark=picture("15-dark")
    assert dark.getpixel((round(24*scale),round(height*.65*scale)))[0]<110
    width-=64
    height=max(320,height-48)
    target=(round(width*scale),round(height*scale))
    ui.resize(window,*target)
    wait(lambda: ui.size(window)==target)
    time.sleep(.35)
    picture("16-resize")
    mode(3,"17-dark-source")
    key("ctrl","End")
    key("ctrl","Home")
    ui.type_text("unsaved")
    time.sleep(.3)
    picture("18-unsaved")
    edit_text("unsaved"+note)
    edit_text("unsaved"+note,busy=True)
    stage="unsaved close"
    # The files button takes 32 points left of the tabs, the new tab button 32 right of them.
    tab_width=min(210,max(112,(width-(386 if width>=680 else 180)-64)//2))
    click(32+tab_width-14,16 if win else 48)
    def refused():
        if ui.dialog(window) is not None:
            ui.key("Escape")
            print("Cancelled close dialog",flush=True)
            return True
        if "Saving isn't available" in log.read_text(errors="replace"):
            print("Close refused automatically. Cancel button not run.",flush=True)
            return True
    wait(refused)
    picture("19-cancelled")
    assert "night ferry" in ui.title(window).lower()
    edit_text("unsaved"+note)
    key("ctrl","z")
    edit_text(note)
    mode(0,"20-restored")
    stage="quit"
    ui.key("ctrl","q")
    try:
        assert proc.wait(timeout=8)==0
    except subprocess.TimeoutExpired:
        if not win:
            print("Waiting threads",[(p.name,(p/"wchan").read_text()) for p in Path(f"/proc/{proc.pid}/task").iterdir()])
        print("Window still visible",bool(ui.find(proc.pid)))
        raise
    assert path.read_bytes()==note.encode() and second.read_bytes()==b"# Island map\n\nSouth landing."
    print("Quit with both original notes intact",flush=True)


failures=[]
for scale in (1,1.5,2):
    folder=out/str(round(scale*100))
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp).resolve()
        home=root/"profile"
        home.mkdir()
        config=home/"config"
        config.write_text("appearance = light\ntab-style = top\nautosave = false\n")
        if not win and scale==2:
            (home/"state").write_text("window = 600 450 1400 1080\n")
        path,second=root/"Night ferry.md",root/"Island map.md"
        path.write_bytes(note.encode())
        second.write_bytes(b"# Island map\n\nSouth landing.")
        env=dict(os.environ,HOME=str(root),SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_SCALE=str(scale),
                 SIMPLEMD_BLOOD_EDIT_ONLY=str(root),GSETTINGS_BACKEND="memory",LANG="C.UTF-8")
        env.pop("DBUS_SESSION_BUS_ADDRESS",None)
        log=root/"desktop.log"
        window=None
        with log.open("w") as output:
            proc=subprocess.Popen([exe,path],env=env,cwd=root,stdout=output,stderr=output)
            try:
                exercise(path,second,config,log)
            except Exception:
                import traceback
                traceback.print_exc()
                failures.append((scale,stage))
                print(log.read_text(errors="replace")[-700:],flush=True)
                if stage not in ("launch","quit") and window and proc.poll() is None and ui.active(window):
                    ui.shot(window).save(folder/"failure.png")
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)
assert not failures,failures
