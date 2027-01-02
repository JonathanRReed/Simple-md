"""Instrument an isolated release copy only. Run from blood through mac-slot."""
from pathlib import Path
import os
import shutil
import subprocess
from instrument import candidate
import hashlib

assert os.environ.get("MAC_SLOT_HELD")
root = Path(__file__).resolve().parents[2]
app = root/"app"
cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT", Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
out = root/"build/measure"
out.mkdir(exist_ok=True,parents=True)
subprocess.run([app/"alone","build","app.main","--release","-o","simplemd-blood"],check=True)
mirror = cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
print("load",os.getloadavg(), "app bytes", (mirror/"simplemd-blood").stat().st_size+(app/"Info.plist").stat().st_size,flush=True)
with candidate(mirror) as stage:
    if os.environ.get("READER_PAINT")=="only":
        import cpu_only
        cpu_only.strip_backend(stage)
        subprocess.run([root/"bloodw","build","app.main","--release","-o","small"],cwd=stage,check=True)
        cpu_only.verify(stage/"small")
        for name in ["metal_mac.m","paint_cache.inc"]:
            shutil.copy(mirror/"pkg/ui/mac"/name,stage/"pkg/ui/mac"/name)
    def patch(name,old,new):
        p = stage/name
        s = p.read_text()
        assert old in s,old
        p.write_text(s.replace(old,new,1))
    shutil.copy(app/"proof/measure.in",stage/"app/measure.blood")
    patch("app/native/app.m","#include <fcntl.h>",'#include <fcntl.h>\n#include "measure.inc"')
    patch("app/native.blood","fn start(", 'fn until(deadline: u64) = "sm_until"\n    fn start(')
    patch("app/native.blood","fn wake(", 'fn mark(stage: u32) = "sm_mark"\n    fn wake(')
    patch("app/main.blood","mactext.Native.connect()", "Bell.mark(0)\n    mactext.Native.connect()")
    patch("app/main.blood","for f in launch.files",'''if steps is .Some(s) { if s.starts_with("cold ") { d.open_file(s[5..s.len()].clone(), 0, jobs) } }
        for f in launch.files''')
    patch("app/main.blood","let papers =", "Bell.mark(1)\n        let papers =")
    patch("app/main.blood","code = drive(", "code = measure(")
    for before,step in [("let store.File",3),("let shot = doc.snapshot",4),("tell(News { pane, turn, path: path.clone(), doc: .Some(move doc), tree: move tree",5),("let tree = markdown.parse_all",13),("let read: Option<page.Reading>",14)]:
        patch("app/work.blood",before, f"Bell.mark({step})\n    "+before)
    for before,step in [("ensure_app_initialized(tstr);",15),("s->metal = document_mode ? document_renderer() : ui_metal_create((__bridge",16)]:
        patch("pkg/ui/mac/shell_mac.m",before, f"sm_mark({step}); "+before)
    patch("pkg/ui/mac/shell_mac.m",'#include "ui_abi.h"', '#include "ui_abi.h"\nextern void sm_mark(uint32_t);')
    patch("pkg/ui/mac/metal_mac.m","m->dropped_frames++;", 'fprintf(stderr,"dropped\\n"); m->dropped_frames++;')
    if not os.getenv("READER_PAINT"):
        patch("pkg/ui/mac/metal_mac.m","target_tex = drawable.texture;",'''[drawable addPresentedHandler:^(id<MTLDrawable> item) {
                fprintf(stderr,"display %.9f\\n",item.presentedTime);
            }];
            target_tex = drawable.texture;''')
    patch("app/native.blood", "fn until(", 'fn stamp(stage: u32) = "sm_mark"\n    fn until(')
    patch("pkg/ui/mac/shell_mac.m","documents = ui_metal_prepare_text();", "documents = ui_metal_prepare_text(); sm_mark(17);")
    patch("pkg/ui/mac/shell_mac.m","    uint64_t mus = ui_metal_render_frame(", "    static bool first = true; if (first) sm_mark(19);\n    uint64_t mus = ui_metal_render_frame(")
    patch("pkg/ui/mac/shell_mac.m","    if (document_mode) ui_metal_end_frame", "    if (first) { sm_mark(22); first = false; }\n    if (document_mode) ui_metal_end_frame")
    patch("app/desk.blood","    let theme = d.theme()", "    let theme = d.theme()\n    Mac.stamp(23)")
    patch("app/desk.blood","            let _ = p.frame", "            if d.office.menu.theme == 9 { Mac.stamp(18) }\n            let _ = p.frame")
    if os.getenv("READER_RESOURCES"):
        metal = "pkg/ui/mac/metal_mac.m"
        shutil.copy(app/"native/resources.inc",stage/"pkg/ui/mac/resources.inc")
        patch(metal,"void ui_metal_end_frame(", '#include "resources.inc"\nvoid ui_metal_end_frame(')
        patch(metal,"m->last_frame = lf;", "m->last_frame = lf; sm_resources(m,target_tex,ri);")
        patch("app/measure.blood","times.push(", "if i%20==0 { Bell.mark(40+i.to_u32()) }\n            times.push(")
    if os.getenv("READER_PAIRED"):
        if os.getenv("READER_LAYER_TRIAL"):
            replace = "s->metal_view.layer = [s->metal_view makeBackingLayer];"
            patch("pkg/ui/mac/shell_mac.m",replace,
                  'if (getenv("SMD_REPLACE_LAYER")) '+replace)
        native = stage/"app/native"
        shutil.copy(app/"proof/tab_cost.inc",native/"tab_cost.inc")
        patch("app/native/app.m",'#include "measure.inc"','static void tab_cost(void);\n#include "measure.inc"')
        patch("app/native/measure.inc","    static uint64_t start;", "    if (stage==12 || stage==26) tab_cost();\n    static uint64_t start;")
        with (native/"app.m").open("a") as file:
            file.write('\n#include "tab_cost.inc"\n')
        create = "win = [[NSWindow alloc] initWithContentRect:rect styleMask:mask backing:NSBackingStoreBuffered defer:NO];"
        patch("pkg/ui/mac/shell_mac.m",create,"sm_mark(24); "+create+" sm_mark(25);")
        tabs = (app/"proof/tabs.in").read_text()
        tabs = tabs.replace("LAYER_TRIAL","true" if os.getenv("READER_LAYER_TRIAL") else "false")
        patch("app/measure.blood",'    if mode != "cold" {',tabs+'    if mode != "cold" {')
        patch("app/measure.blood",'if mode != "large" {','if mode == "scroll" {')
    trial = os.getenv("READER_PAINT")
    if trial:
        import paint
        paint.install(root,stage,patch)
        if trial=="only": cpu_only.strip_backend(stage)
        if trial == "objects":
            # IR emission cannot see calls from the native adapter. Root the
            # callback explicitly in this copy, never in the executable.
            patch("app/main.blood","let args = std.os.args()", """let args = std.os.args()
        let probe = [0u8; 4]
        paint_rows(mut probe,4,1,0,[paint.Item { x: 0.0, y: 0.0, w: 1.0, h: 1.0 }],[],1)""")
            subprocess.run([root/"tools/target-objects","--instrument"],cwd=stage,check=True)
            raise SystemExit(0)
    if os.getenv("LOOK_MEMORY"):
        # Keep the window and surface sizes fixed. Change only the space
        # reserved for the previous tab strip and footer in the test copy.
        patch("app/native/app.m","fitDocument(window_of(host));\n    return 0;",
              'fitDocument(window_of(host));\n    return getenv("LOOK_OLD_ROOM") ? 32+(tabsFor(window_of(host)).count>=2 ? 28 : 0) : 0;')
        patch("app/measure.blood","if !trial && i==0", "if i==0")
        patch("app/measure.blood","if trial && path.lines().len()==10", "if !trial && path.lines().len()==10")
        patch("pkg/ui/mac/paint.inc","pool->shown=b;", """pool->shown=b;
    size_t bytes=0;
    for(int j=0;j<3;j++) if(pool->slots[j].surface) bytes+=IOSurfaceGetAllocSize(pool->slots[j].surface);
    fprintf(stderr,"buffers %zu\\n",bytes);""")
    exe = stage/"probe"
    subprocess.run([root/"bloodw","build","app.main","--release","-o","probe"],cwd=stage,check=True)
    if trial=="only":
        cpu_only.verify(exe)
        shutil.copy(exe,out/"only")
        raise SystemExit(0)
    if trial=="prepare":
        shutil.copy(exe,out/"probe")
        if os.getenv("READER_PRINT_TRIAL"):
            patch("app/package.blood",'"PDFKit", ',"")
            patch("app/native/paper.inc","PDFDocument *doc = [[PDFDocument alloc]",'''NSBundle *kit=[NSBundle bundleWithPath:@"/System/Library/Frameworks/PDFKit.framework"];
        PDFDocument *doc = [[[kit classNamed:@"PDFDocument"] alloc]''')
            subprocess.run([root/"bloodw","build","app.main","--release","-o","lazy"],cwd=stage,check=True)
            shutil.copy(stage/"lazy",out/"lazy")
        raise SystemExit(0)
    if trial in ("pictures","gallery"):
        paint.pictures(root,stage,exe,out)
        raise SystemExit(0)
    for size in [5,50]:
        para = b"## A heading\n\n" + b"The cabin stood at the far side of the lake. "*10 + b"\n\n"
        (stage/f"{size}.md").write_bytes((para*(size*1000000//len(para)+1))[:size*1000000])
    if trial=="windows":
        paint.windows(root,stage,exe,out)
        raise SystemExit(0)
    if os.getenv("READER_PAIRED"):
        from paired import measure
        measure(root,stage,exe,out)
        raise SystemExit(0)
    cold_runs = int(os.environ.get("READER_STARTS", "3"))
    for mode,src in [("cold",root/"spikes/page/sample.md"),("scroll",stage/"5.md"),("large",stage/"50.md")]:
        for i in range(cold_runs if mode=="cold" else 3):
            (stage/"steps").write_text(f"{mode} {src}")
            result = subprocess.run([exe,"--window-drive",stage/"steps"],env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(stage/f"{mode}{i}")),capture_output=True,text=True,timeout=5)
            log = result.stderr
            (out/f"{mode}{i}.log").write_text(log)
            if result.returncode or "command buffer failed" in log: raise RuntimeError(log[-1000:])
            print("renderer drops",log.splitlines().count("dropped"),end=" ")
            marks = {}
            for line in log.splitlines():
                if line.startswith("mark "):
                    fields = line.split()
                    marks.setdefault(int(fields[1]), list(map(float,fields[2:])))
            first = marks[6][0]-marks.get(2,[0])[0]
            print(mode,i,"load",round(os.getloadavg()[0],2),"first",round(first,2),"full",round(marks[7][0]-marks.get(2,[0])[0],2),"phases", {k:round(v[0],1) for k,v in marks.items() if k<=5 or k>=13},flush=True)
            if 12 in marks:
                print("rest MB and graphics MB",marks[12][1:3],"idle CPU ms",round(marks[12][3]-marks[11][3],3),flush=True)
            if mode=="scroll":
                frames = sorted(int(l.split()[1])/1e6 for l in log.splitlines() if l.startswith("frame "))
                shown = [float(l.split()[1]) for l in log.splitlines() if l.startswith("display ") and float(l.split()[1])>0]
                print("scroll MB and graphics MB",marks[8][1:3],"p95",round(frames[113],2),"late",sum(t>1000/120 for t in frames),"present times",len(shown),"jump",round(marks[10][0]-marks[9][0],2),flush=True)
