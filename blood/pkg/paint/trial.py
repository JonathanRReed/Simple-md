"""Instrument only the disposable copy and package it with the normal plist."""
import os
from pathlib import Path
import shutil
import subprocess
import keys


def prepare(stage):
    # Same compiler workspace and probes on both sides of the comparison.
    if os.getenv("TRIAL_BASE"):
        for name in ("pkg/paint/paint.blood", "app/native/app.m", "app/native/toolbar.inc", "pkg/ui/mac/metal_mac.m",
                     "pkg/ui/mac/shell_mac.m", "pkg/ui/mac/damage.h", "pkg/ui/mac/paint_cache.inc", "pkg/ui/mac/paint.inc"):
            (stage/name).write_bytes(subprocess.check_output(
                ["git","show",os.environ["TRIAL_BASE"]+":blood/"+name],cwd=keys.root))


def install(stage, patch):
    def after(file, token, n):
        patch(file,token,token+f"\n        Mac.stamp({n})")

    def around(file, token, n):
        patch(file,token,f"Mac.stamp({n})\n        {token}\n        Mac.stamp({n+1})")

    patch("drive.blood",'        if what == "benchmark-picker"',
          Path(__file__).with_suffix(".in").read_text()+'        if what == "benchmark-picker"')
    patch("native.blood","fn start(", 'fn stamp(stage: u32) = "sm_stamp"\n    fn start(')
    patch("native/app.m",'#include "measure.inc"',r'''#include "measure.inc"
void sm_stamp(unsigned n) {
    if (getenv("STAGES")) fprintf(stderr,"time %u %llu\n",n,blood_ui_now_ns());
}''')
    shell="../pkg/ui/mac/shell_mac.m"
    patch(shell, "if (!offscreen_only) set_display_link_active(s, any_active);", r'''if (!offscreen_only) {
        set_display_link_active(s, any_active);
        if (getenv("LINK_PROOF")) fprintf(stderr,"tick %d %d %d\n",any_active,s->display_link!=nil,s->link_running);
    }''')
    patch("../pkg/ui/mac/paint.inc", "pool->shown=b;", r'''    pool->shown=b;
    if (getenv("LINK_PROOF")) {
        CFTypeRef info=IOSurfaceCopyValue(b->surface,kIOSurfaceColorSpace);
        CGColorSpaceRef space=info ? CGColorSpaceCreateWithPropertyList(info) : NULL;
        CGColorSpaceRef expected=CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
        fprintf(stderr,"srgb %d\n",space && CFEqual(space,expected));
        if (info) CFRelease(info);
        if (space) CGColorSpaceRelease(space);
        CGColorSpaceRelease(expected);
    }''')
    patch("native/toolbar.inc", "bar.modes.selectedSegment=mode;", r'''{
            if (getenv("LINK_PROOF")) fprintf(stderr,"assign %ld %u\n",(long)bar.modes.selectedSegment,mode);
            bar.modes.selectedSegment=mode;
        }''')
    patch("../pkg/ui/mac/metal_mac.m","&& !upload_idle_atlas(m, ri)) {",
          r'''&& !upload_idle_atlas(m, ri)) {
            if (m->color_atlas_tex) fprintf(stderr,"color blit\n");''')
    patch(shell, "s->scale = (kind & UI_WINDOW_SCALE_1X)", 's->scale = getenv("SMD_1X") || (kind & UI_WINDOW_SCALE_1X)')
    patch("../pkg/ui/mac/metal_mac.m","m->device = ui_default_device();", 'fprintf(stderr,"metal device\\n"); m->device = ui_default_device();')
    patch("native/measure.inc","#include <mach/mach.h>", "#include <mach/mach.h>\n#include <malloc/malloc.h>")
    patch("native/measure.inc","    struct rusage usage;",r"""    if (stage>=200) {
        malloc_statistics_t heap={0};
        malloc_zone_statistics(NULL,&heap);
        fprintf(stderr,"live %u %zu %u\n",stage,heap.size_in_use,heap.blocks_in_use);
    }
    struct rusage usage;""")
    patch("native/measure.inc","    fprintf(stderr,\"mark", '    fprintf(stderr,"peak %lld\\n",info.ledger_phys_footprint_peak);\n    fprintf(stderr,"mark')
    patch(shell,"#import <Cocoa/Cocoa.h>","#import <Cocoa/Cocoa.h>\nextern void sm_stamp(unsigned);")
    for n,line in enumerate(("[NSApplication sharedApplication];","[NSApp finishLaunching];",
            "win = [[NSWindow alloc] initWithContentRect:rect styleMask:mask backing:NSBackingStoreBuffered defer:NO];")):
        patch(shell,line,f"sm_stamp({10+2*n}); {line} sm_stamp({11+2*n});")
    for n,line in enumerate(("[mv interpretKeyEvents:@[e]];","[NSApp updateWindows];","NSEvent *e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:until inMode:NSDefaultRunLoopMode dequeue:YES];")):
        patch(shell,line,f"sm_stamp({40+2*n}); {line} sm_stamp({41+2*n});")
    patch("main.blood","    mactext.Native.connect()", "    Mac.stamp(0)\n    mactext.Native.connect()")
    around("main.blood","let settings = read_settings()",2)
    around("desk.blood","let theme = d.theme()\n        let m = theme.measures(std.num.max(w - theme.side * 2.0, 80.0))",6)
    around("desk.blood","let theme = d.theme()",4)
    after("desk.blood","Mac.attach(p.host)",16)
    around("desk.blood","d.restore_sidebar(papers)",17)
    around("desk.blood","let _ = p.frame(papers, at)",19)
    around("desk.blood","build_menus(d.office.logs != \"\")",25)
    around("desk.blood","if first { d.office.list_recent() }",27)
    patch("pane.blood","    let _ = p.stage.show(p.host, flags)", "    assert p.stage.show(p.host, flags)!=0")
    patch("desk.blood","            p.draw(recent, if moving { 7 } else { 6 } | off | sync)",'''            Mac.stamp(21)
            p.draw(recent, if moving { 7 } else { 6 } | off | sync)
            if p.ready && !p.stage.seen.words.is_empty() { Mac.stamp(22) }''')
    patch("native/life.inc","    if (stage==1) began=blood_ui_now_ns();",'''    if (stage==1) began=blood_ui_now_ns();
    if (getenv("PHASES")) fprintf(stderr,"phase %u %llu\\n",stage,blood_ui_now_ns());''')
    patch("drive.blood","                    let start = ui.WindowHost.now_ns()\n                    assert Mac.test_step(host,step", "                    Mac.stamp(59)\n                    let start = ui.WindowHost.now_ns()\n                    assert Mac.test_step(host,step")
    patch("drive.blood","let end = ui.WindowHost.now_ns()-start\n                    assert Mac.submissions()",'''let end = ui.WindowHost.now_ns()-start
                    if group==0 { Mac.stamp(80) }
                    assert Mac.submissions()''')
    patch("desk.blood","    d.take_orders(mut papers, jobs)", "    Mac.stamp(60)\n    d.take_orders(mut papers, jobs)")
    around("desk.blood","let editing = if d.office.logs != \"\" {\n        d.editors(mut papers, io, jobs)\n    } else { IDLE }",61)
    patch("drive.blood","    settle(id, mut papers, jobs, news, io)",'''    if steps.starts_with("launch-probe") {
        let end=ui.WindowHost.now_ns()+4_000_000_000
        loop {
            let desk=std.hot.box_take<Desk>(id)
            let p:view Pane=desk.panes[0]
            let host=p.host
            let ready=p.ready && !p.stage.seen.words.is_empty()
            std.hot.box_put<Desk>(id,move desk)
            if ready {
                let token=ui.WindowHost.gpu_fence(host,0)
                while token!=0 { token=ui.WindowHost.gpu_fence(host,token) }
                Mac.stamp(23)
                Mac.mark(70)
                break
            }
            assert ui.WindowHost.now_ns()<end
            let _=round(id,mut papers,jobs,news,io,1)
        }
        let _=round(id,mut papers,jobs,news,io,0)
        Mac.mark(71)
        return 0
    }
    settle(id, mut papers, jobs, news, io)''')


if __name__=="__main__":
    assert os.environ["MAC_SLOT_HELD"]
    keys.build(install, prepare)
    bundle=keys.exe.parent/(os.environ["TRIAL"]+".app")
    dest=bundle/"Contents/MacOS"
    dest.mkdir(parents=True,exist_ok=True)
    shutil.copy(keys.app/"Info.plist",dest.parent)
    binary=dest/"simplemd-blood"
    shutil.copy(keys.exe,binary)
    subprocess.run(["strip","-x",binary],check=True)
    subprocess.run(["codesign","--force","--sign","-",bundle],check=True)
