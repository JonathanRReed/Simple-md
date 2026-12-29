"""Prepare with editor_measure.py life, then tools/proofs "$PWD/build/life" life.py."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def install(app,stage,patch):
    shutil.copy(app/"proof/life.inc",stage/"app/native")
    patch("native/app.m","static BOOL screensAsleep;",'static BOOL screensAsleep;\n#include "life.inc"')
    patch("native/app.m",'if ([step isEqual:@"nearby-roots"])', '''if ([step isEqual:@"life"]) return transition(w,v,value);
        if ([step isEqual:@"nearby-roots"])''')
    patch("native/app.m","testBoard ? (!testWindow", "testBoard && !cover ? (!testWindow")
    patch("native/app.m","NSApp.hidden && !testBoard", "NSApp.hidden")
    patch("native.blood","fn start(", 'fn until(deadline: u64) = "sm_until"\n    fn submissions() -> u32 = "sm_submissions"\n    fn start(')
    patch("native.blood","fn submissions()", 'fn after_poll(stage: u32) = "sm_resize"\n    fn submissions()')
    patch("desk.blood","        for j in 0..n { d.event", "        Mac.after_poll(0)\n        for j in 0..n { d.event")
    patch("drive.blood",'        if what == "benchmark-picker"',(app/"proof/life.in").read_text()+'        if what == "benchmark-picker"')
    patch("../pkg/ui/mac/shell_mac.m","    [NSApp finishLaunching];",'''    const char *file=getenv("SMD_LAUNCH_FILE");
    if (file) [NSApp.delegate application:NSApp openURLs:@[[NSURL fileURLWithPath:@(file)]]];
    [NSApp finishLaunching];''')
    patch("../pkg/ui/mac/shell_mac.m","    if (scale < 1.0f) scale = 2.0f;\n    s->scale = scale;",'''    extern float probeScale;
    if (probeScale) scale=probeScale;
    if (scale < 1.0f) scale = 2.0f;
    s->scale = scale;''')
    patch("../pkg/ui/mac/shell_mac.m","    if (document_mode) ui_metal_end_frame",'''    extern unsigned submissions;
    if (mus) submissions++;
    if (document_mode) ui_metal_end_frame''')
    patch("../pkg/ui/mac/paint.inc","    return IOSurfaceCreate",'''    extern bool denySurface;
    if (denySurface) { fprintf(stderr,"surface denied\\n"); return NULL; }
    return IOSurfaceCreate''')
    patch("../pkg/ui/mac/paint.inc","static bool present_page(", "extern void sm_resize(unsigned);\nstatic bool present_page(")
    patch("../pkg/ui/mac/paint.inc","        b=acquire_buffer(pool,stride);","        sm_resize(2); b=acquire_buffer(pool,stride); sm_resize(3);")
    patch("../pkg/ui/mac/paint.inc","    pool->shown=b;","    sm_resize(4); pool->shown=b;")
    patch("../pkg/ui/mac/shell_mac.m","    uint64_t mus = ui_metal_render_frame(", "    extern void sm_resize(unsigned); sm_resize(1);\n    uint64_t mus = ui_metal_render_frame(")
    patch("../pkg/ui/mac/shell_mac.m","    if (mus) submissions++;","    sm_resize(6); if (mus) submissions++;")
    patch("../pkg/ui/mac/paint.inc","    [CATransaction flush];",'''    if (pool->upper.contents!=(__bridge id)b->surface || !count ||
        IOSurfaceGetWidth(b->surface)!=(size_t)pw || IOSurfaceGetHeight(b->surface)!=(size_t)ph ||
        pool->upper.bounds.size.width*scale!=pw || pool->upper.bounds.size.height*scale!=ph) abort();
    fprintf(stderr,"shown %d %d %.1f\\n",pw,ph,scale);
    sm_resize(5); [CATransaction flush];''')


def run():
    assert os.environ["MAC_SLOT_HELD"]
    exe=Path(sys.argv[1]).resolve()
    tests={
        "launch":"state",
        "windows":"cmd n\nstate\nlife separate",
        "resize":"sweep-size",
        "resize-check":"sweep-size",
        "geometry":"life full\nlife normal\nlife 1x\nlife 2x\nappearance dark\nstate\nappearance light\nstate",
        "sleep":"cycle sleep wake",
        "cover":"cycle cover uncover",
        "hidden":"cycle hide unhide",
        "minimize":"cycle minimize restore",
        "drag":"at cabin\npull",
        "find":"menu 14\ntype cabin\nscroll -540\nstate",
        "input":"menu 51\nmark に\nmark 日本\ncommit 日本\nblink\nmenu 52",
        "failure":"menu 51\ntype Saved.\nlow-memory\nmenu 52",
    }
    if "CASE" not in os.environ:
        with (exe.parent/"life.txt").open("w") as log:
            print("load",os.getloadavg(),file=log)
            failed=[]
            for name in tests:
                env=dict(os.environ,CASE=name)
                p=subprocess.run([Path(__file__).resolve().parents[2]/"tools/proofs",exe,"life.py"],env=env)
                if p.returncode: failed.append(name)
                print(name,p.returncode,file=log,flush=True)
            assert not failed,failed
        return
    name=os.environ["CASE"]
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root=Path(tmp)
        note=root/"note.md"
        text="The cabin at the far side of the lake. Zzzqqqqtypo.\r\n\r\n"*60
        note.write_bytes(text.encode())
        steps=root/"steps"
        prefix="" if name=="launch" else f"open {note}\n"
        steps.write_text(prefix+tests[name]+"\nmenu 7\nquit?\n")
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/settings",SIMPLEMD_BLOOD_EDIT_ONLY=tmp,SIMPLEMD_BLOOD_DRAW=os.getenv("RESIZE_DRAW","cpu") if name=="resize" else "cpu")
        if name=="launch": env["SMD_LAUNCH_FILE"]=str(note)
        if name!="resize": env["SMD_CHECK_PAINT"]="1"
        p=subprocess.run([exe,"--window-drive",steps],env=env,capture_output=True,text=True,timeout=9)
        log=p.stderr
        (exe.parents[3]/f"life-{name}.log").write_text(log)
        if p.returncode:
            print(log[-1000:])
            sys.exit(1)
        if name=="launch": assert "file note.md ready true" in log
        if name=="windows": assert "windows 2 " in log
        if name=="geometry":
            assert "shown 900 820 1.0" in log and "shown 1800 1640 2.0" in log
            assert "dark true" in log and "dark false" in log
        if name=="find": assert "matches 60" in log and "offset 0.0" not in log
        if name=="failure": assert "surface denied" in log
        if name=="resize":
            ms=sorted(int(l.split()[1])/1e6 for l in log.splitlines() if l.startswith("resize "))
            assert len(ms)==120
            with (exe.parent/"life-resize.log").open("a") as log:
                print("p95",ms[113],"late",sum(t>1000/120 for t in ms),file=log)
        assert note.read_bytes()==(dict(failure="Saved.",input="日本").get(name,"")+text).encode()


if __name__=="__main__": run()
