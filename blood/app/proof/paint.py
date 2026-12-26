"""Instrument only the copy. Run each inactive window through tools/proofs."""
import os
import shutil
import statistics
import subprocess


def install(root, stage, patch):
    shell = "pkg/ui/mac/shell_mac.m"
    metal = "pkg/ui/mac/metal_mac.m"
    native = "app/native/measure.inc"
    cpu = "pkg/ui/mac/paint.inc"
    shutil.copy(root/"app/proof/paint_random.inc",stage/"pkg/ui/mac")
    patch(cpu,"static bool present_page(", '#include "paint_random.inc"\nstatic bool present_page(')
    patch(cpu,"    Painted next={list,", "    paint_random();\n    Painted next={list,")
    patch(metal,"if (!elapsed) {\n                m->dropped_frames++;", 'if (!elapsed) { fprintf(stderr,"dropped\\n"); m->dropped_frames++;')
    patch(metal,"m->device = ui_default_device();", 'fprintf(stderr,"device request\\n"); m->device = ui_default_device();')
    patch(metal,"if (!open_ui_pipelines(m,", 'fprintf(stderr,"shader request\\n"); if (!open_ui_pipelines(m,')
    patch(native,"#include <mach/mach.h>", '#include <mach-o/dyld.h>\n#include <mach/mach.h>')
    patch(native,"    struct rusage usage;", r'''    if (stage==6 || stage==26) {
        for (uint32_t i=0;i<_dyld_image_count();i++) {
            const char *file=_dyld_get_image_name(i);
            if (file && strstr(file,"/Metal.framework/")) fprintf(stderr,"framework %s\n",file);
        }
    }
    struct rusage usage;''')
    # Force one stalled frame only in the byte-comparison pass.
    patch(cpu,"    PageBuffer *retire=NULL;", """    static unsigned debug_frame;
    bool stall=getenv("SMD_DAMAGE") && ++debug_frame==20;
    PageBuffer *retire=NULL;""")
    patch(cpu,"if (IOSurfaceIsInUse(b->surface))","if (stall || IOSurfaceIsInUse(b->surface))")
    patch(cpu,"    CFRelease(retire->surface);",'    fprintf(stderr,"retire busy\\n"); CFRelease(retire->surface);')
    patch(cpu,"    bool wrap=true;",'    bool wrap=!getenv("SMD_COPY");')
    patch(cpu,"    int origin=0;", '''    if (getenv("SMD_DAMAGE")) fprintf(stderr,"damage %d %zu %d\\n",d.dy,area,d.n);
    int origin=0;''')
    patch(cpu,"    if (!present_page(capture,z))",'''    static bool first=true;
    if (first) { sm_mark(36); first=false; }
    if (!present_page(capture,z))''')
    patch(metal,'#include "paint.inc"', 'extern void sm_mark(uint32_t);\n_Atomic uint64_t sm_gpu_ns;\n#include "paint.inc"')
    patch(metal,"if (done.status != MTLCommandBufferStatusCompleted) {\n                if (cb_flags",
          '''atomic_fetch_add(&sm_gpu_ns,(uint64_t)((done.GPUEndTime-done.GPUStartTime)*1e9));
            if (done.status != MTLCommandBufferStatusCompleted) {
                if (cb_flags''')
    for line,step in [("[NSApplication sharedApplication];",28),("[NSApp setDelegate:g_app_delegate];",29),
                      ("[NSApp finishLaunching];",30),("ensure_app_initialized(tstr);",31),
                      ("win = [[NSWindow alloc] initWithContentRect:rect styleMask:mask backing:NSBackingStoreBuffered defer:NO];",32),
                      ("s->scale = (float)win.backingScaleFactor;",33)]:
        patch(shell,line,line+f" sm_mark({step});")
    patch(shell,"defer:NO]; sm_mark(32);",'defer:getenv("SMD_DEFER")!=NULL]; sm_mark(32);')
    patch(shell,"s->scale = (kind & UI_WINDOW_SCALE_1X)",'s->scale = getenv("SMD_1X") || (kind & UI_WINDOW_SCALE_1X)')
    patch(native,"static uint64_t start;", "extern void blood_ui_document_menus(void); static uint64_t start;")
    patch(native,"if (!stage) start = now;", 'if (!stage) start = now; if (stage==6) { fprintf(stderr,"readable %llu\\n",now); blood_ui_document_menus(); }')
    patch(native,"#include <mach/mach.h>","#include <mach/mach.h>\n#include <libproc.h>")
    patch(native,"struct rusage usage;", '''extern _Atomic uint64_t sm_gpu_ns;
    if (stage==27 || stage==8) fprintf(stderr,"gpu %u %llu\\n",stage,(uint64_t)sm_gpu_ns);
    struct rusage_info_v6 energy={0};
    if (proc_pid_rusage(getpid(),RUSAGE_INFO_V6,(rusage_info_t *)&energy)==0)
        fprintf(stderr,"energy %u %llu\\n",stage,energy.ri_energy_nj);
    struct rusage usage;''')
    patch("app/measure.blood","times.push(","if i%20==0 { Bell.mark(40+i.to_u32()) }\n            times.push(")
    patch("app/measure.blood","let start = ui.WindowHost.now_ns()", "Bell.mark(27)\n        let start = ui.WindowHost.now_ns()")
    patch("app/measure.blood",'if mode != "large" {','if mode == "scroll" {')
    tabs=(root/"app/proof/tabs.in").read_text().replace("LAYER_TRIAL","true")
    if os.getenv("READER_PAINT")=="prepare":
        shutil.copy(root/"app/proof/start_trial.inc",stage/"pkg/ui/mac")
        patch(metal,"UiMetal *ui_metal_prepare_text(void) {","static void try_first_page(UiMetal *);\nUiMetal *ui_metal_prepare_text(void) {")
        patch(metal,"if (!m->device) return m;","if (!m->device) { try_first_page(m); return m; }")
        patch(metal,'#include "paint.inc"', '#include "paint.inc"\n#include "start_trial.inc"')
        patch(cpu,"        b=acquire_buffer(pool,stride);","        b=acquire_buffer(pool,stride); if (getenv(\"SMD_STAGES\")) sm_mark(37);")
        patch(cpu,"    pool->shown=b;","    if (getenv(\"SMD_STAGES\")) sm_mark(38); pool->shown=b;")
        patch(cpu,"    [CATransaction flush];","    if (getenv(\"SMD_STAGES\")) sm_mark(39); [CATransaction flush];")
        # Keep the inactive orderBack control separate from AppKit selection.
        patch("app/native/app.m","            testWindow = w;",'''            NSWindow *old = current();
            if (getenv("SMD_SELECT_TAB") && old && old!=w && old.tabGroup && old.tabGroup==w.tabGroup) {
                testWindow=w;
                w.level=NSNormalWindowLevel-1;
                w.tabGroup.selectedWindow=w;
                return;
            }
            testWindow = w;''')
        patch("app/native/app.m","uint64_t sm_key(void) { return host_of(current()); }",r'''uint64_t sm_key(void) {
    NSWindow *w=current();
    if (w && w.tabbedWindows.count==10)
        fprintf(stderr,"selected %d\n",w.tabGroup.selectedWindow==w);
    return host_of(w);
}''')
        import tab_pairs
        tabs=tab_pairs.install(tabs).replace("2_200_000_000","1_100_000_000")
    tabs=tabs.replace("0..20u64","0..200u64").replace("0.02)","0.003)").replace("2_200_000_000","300_000_000")
    patch("app/measure.blood",'    if mode != "cold" {',tabs+'    if mode != "cold" {')


def inputs(root,stage):
    code="""## Trail markers

~~~swift
func next(_ i: Int) -> Int { i + 1 } // marker
~~~

| Mark | Miles |
| --- | ---: |
| Red | 1.75 |
| Blue | 4.0 |

"""
    prose="The cabin stood at the far side of the lake. "*8+"\n\n"
    for name,body in [("code",code),("prose",prose)]:
        (stage/(name+".md")).write_text(body*70)
    return code,prose


def variants(root,bodies):
    notes=[(root/"app/proof"/(n+".md")).read_text() for n in ("first","live","second")]
    leads=notes+[
        "> A quote with **emphasis**.\n>\n> - [x] Walk\n> - [ ] Run",
        "~~~python\ndef total(values):\n    return sum(values)  # miles\n~~~",
        "~~Cancelled~~ • 東京 • café • 👩🏽‍💻 • العربية • Ελληνικά",
        "### Derivation\n\n$$\n\\sum_{k=1}^{n} k = \\frac{n(n+1)}{2}\n$$",
        "| Section | Rate |\n| :--- | ---: |\n| East | 22% |\n| West | 18% |",
    ]
    for k,body in enumerate(bodies):
        for theme,lead in enumerate(leads):
            yield k,theme,lead+"\n\n"+body


def pictures(root,stage,exe,out):
    import numpy as np
    from PIL import Image
    code,prose=inputs(root,stage)
    # A generated sRGB gradient and hard edges reveal filtering errors.
    rgb=np.zeros((81,125,3),dtype=np.uint8)
    rgb[:,:,0]=np.arange(125)*2
    rgb[::6,:,1]=230
    rgb[:,::7,2]=180
    Image.fromarray(rgb).save(stage/"bands.png")
    bodies=[
        (root/"spikes/page/sample.md").read_text(),
        code+"~~Old~~ and new.  $x^2 + y^2$\n\n$$\n\\frac{a}{b} + \\sqrt{c}\n$$\n",
        (root/"app/proof/components.mdx").read_text(),
        "![Bands](bands.png)\n\n~~~mermaid\nflowchart LR\n A[Oak] --> B[Pine]\n B -.-> C[Elm]\n~~~\n",
        (root/"app/proof/complex.md").read_text()+"\n\n"+prose+"\n\n猫 🍊\n",
    ]
    failures=0
    extra=os.environ["READER_PAINT"]=="gallery"
    cases=variants(root,bodies) if extra else ((k,t,body) for k,body in enumerate(bodies) for t in range(8))
    tested=set()
    for k,theme,body in cases:
        tested.add(body)
        note=stage/("page.mdx" if k==2 else "page.md")
        note.write_text(body)
        width=641+theme*40 if extra else 901
        for scale in [1,2]:
            label=("extra" if extra else "page")+f"-{k}-{theme}-{scale}"
            images=[]
            for backend in ["metal","cpu"]:
                dest=out/f"{label}-{backend}.png"
                env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(stage/"private"),SIMPLEMD_BLOOD_DRAW=backend)
                if scale==1: env["SMD_1X"]="1"
                if backend=="cpu":
                    env["SMD_CHECK_PAINT"]="1"
                    if not extra and k==theme==0 and scale==1: env["SMD_RANDOM_PAINT"]="1"
                result=subprocess.run([exe,"--headless-render",note,dest,"--width",str(width),"--height","820",
                    "--theme","dark" if theme%2 else "light","--colors",str(theme//2),"--scroll","0.5"],
                    env=env,capture_output=True,text=True,check=False)
                if result.returncode: raise RuntimeError((label,backend,result.stderr[-1500:]))
                if env.get("SMD_RANDOM_PAINT"):
                    assert "checked 20000" in result.stderr
                    print(result.stderr,flush=True)
                with Image.open(dest) as im:
                    assert im.size==(width*scale,820*scale),im.size
                    images.append(np.array(im.convert("RGBA"),dtype=np.int16))
            diff=np.abs(images[0]-images[1]).max(2)
            y,x=np.unravel_index(diff.argmax(),diff.shape)
            print(label,np.count_nonzero(diff>2),int(diff.max()),x,y,flush=True)
            failures+=int(diff.max()>2)
    if extra: assert len(tested)==40
    print("pages above two",failures,"of 80",os.getloadavg(),flush=True)


def windows(root,stage,exe,out):
    inputs(root,stage)
    subprocess.run(["clang","-dynamiclib","-fobjc-arc","-framework","Foundation","-lIOReport",
                    root/"app/proof/paint_energy.m","-o",stage/"energy.dylib"],check=True)
    report=(out/"windows.txt").open("w")
    def log(*args):
        print(*args,file=report,flush=True)
        print(*args,flush=True)
    log("load",os.getloadavg())
    def launch(steps,label,backend,debug=False):
        (stage/"steps").write_text(steps)
        path=out/(label+".log")
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(stage/label),SMD_REPORT=str(path),
                 SIMPLEMD_BLOOD_DRAW=backend)
        if backend=="defer": env.update(SIMPLEMD_BLOOD_DRAW="metal",SMD_DEFER="1")
        if backend=="copy": env.update(SIMPLEMD_BLOOD_DRAW="cpu",SMD_COPY="1")
        if debug: env.update(SMD_CHECK_PAINT="1",SMD_DAMAGE="1")
        subprocess.run([root/"tools/proofs",exe,"paint_window.py"],env=env,check=True)
        data=path.read_text()
        assert "command buffer failed" not in data and "dropped" not in data,data[-900:]
        return data
    for name,pairs in [("cold",20),("prose",5),("code",5),("5",5)]:
        cold=name=="cold"
        src=root/"spikes/page/sample.md" if cold else stage/(name+".md")
        steps=("cold " if cold else "scroll ")+str(src)
        order=["metal","cpu","defer"] if cold else ["metal","cpu","copy"]
        results={backend:[] for backend in order}
        for i in range(pairs):
            for which in (order if i%2==0 else reversed(order)):
                label=f"{name}-{i}-{which}"
                data=launch(steps,label,which)
                marks,energy,frames,ws={},{},[],{}
                chip={}
                gpu={}
                for line in data.splitlines():
                    v=line.split()
                    if not v: continue
                    if v[0]=="spawn": spawn=int(v[1])
                    if v[0]=="readable": launch_ms=(int(v[1])-spawn)/1e6
                    if v[0]=="mark": marks.setdefault(int(v[1]),list(map(float,v[2:])))
                    if v[0]=="energy": energy[int(v[1])]=int(v[2])
                    if v[0]=="frame": frames.append(int(v[1])/1e6)
                    if v[0]=="chip": chip[int(v[1])]=float(v[2])
                    if v[0]=="ws": ws[int(v[1])]=float(v[2])
                    if v[0]=="gpu": gpu[int(v[1])]=int(v[2])
                if cold:
                    keys=[0,15,28,29,30,31,32,33,16,18,19,22,6]
                    row=[launch_ms,launch_ms-marks[6][0]]+[marks[b][0]-marks[a][0] for a,b in zip(keys,keys[1:])]
                    if which=="cpu": row.extend([marks[36][0]-marks[19][0],marks[22][0]-marks[36][0]])
                else:
                    assert len(frames)==120
                    row=[max(marks[k][1] for k in [8,40,60,80,100,120,140]),marks[12][1],sorted(frames)[113],
                         sum(t>1000/120 for t in frames),marks[8][3]-marks[27][3],marks[12][3]-marks[11][3],
                         (energy[8]-energy[27])/1e6,(energy[12]-energy[11])/1e6,ws[8]-ws[27],(gpu[8]-gpu[27])/1e6,chip[8],chip[12]/1.1,(ws[12]-ws[11])/1.1,data.count("retire busy")]
                log(label,round(os.getloadavg()[0],2),*[round(x,3) for x in row])
                results[which].append(row)
        for which,rows in results.items():
            log("median",name,which,[round(statistics.median(v),3) for v in zip(*rows)])
    data=launch("scroll "+str(stage/"5.md"),"debug","cpu",True)
    assert data.count("retire busy")>=1
    log("debug frames",data.count("damage "),"retired",data.count("retire busy"))
    notes=[stage/f"tab{i}.md" for i in range(10)]
    for note in notes: shutil.copy(root/"spikes/page/sample.md",note)
    for backend in ("cpu","metal"):
        data=launch("tabs "+"\n".join(map(str,notes)),"tabs-"+backend,backend)
        assert data.count("switch ")==200
        log(backend,"200 tab switches")


def typing(root,stage,exe):
    inputs(root,stage)
    para=b"## A heading\n\n"+b"The cabin stood at the far side of the lake. "*10+b"\n\n"
    (stage/"5.md").write_bytes((para*(5000000//len(para)+1))[:5000000])
    for name in ["prose","code","5"]:
        results={"metal":[],"cpu":[]}
        for i in range(5):
            for backend in (["metal","cpu"] if i%2==0 else ["cpu","metal"]):
                path=stage/f"{name}-{i}-{backend}"
                path.mkdir()
                shutil.copy(stage/(name+".md"),path/"note.md")
                steps=path/"steps"
                steps.write_text(f"open {path}/note.md\nmenu 51\nmeasure fresh\n")
                env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(path/"settings"),
                         SIMPLEMD_BLOOD_EDIT_ONLY=str(path),SIMPLEMD_BLOOD_DRAW=backend)
                result=subprocess.run([exe,"--headless-drive",steps],env=env,
                                      text=True,capture_output=True,timeout=30)
                times=[int(line.split()[-2])/1e6 for line in result.stderr.splitlines()
                       if "finished n 100 p95" in line]
                assert not result.returncode and len(times)==3,result.stderr[-1200:]
                print(name,i,backend,os.getloadavg()[0],times,flush=True)
                results[backend].append(times)
        for backend,rows in results.items():
            print("median typing",name,backend,[round(statistics.median(v),3) for v in zip(*rows)],flush=True)
