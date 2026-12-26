"""Install the single-window paint experiment in the disposable measurement copy."""
import os
import shutil
import subprocess
import statistics


def install(root, stage, patch):
    shutil.copytree(root/"pkg/paint",stage/"pkg/paint")
    shutil.copy(root/"app/proof/paint.in",stage/"app/paint.blood")
    patch("app/package.blood",'deps: [','deps: [Dep { name: "paint", source: .Path { path: "../pkg/paint" } }')
    metal = "pkg/ui/mac/metal_mac.m"
    shell = "pkg/ui/mac/shell_mac.m"
    patch(shell,"build_native_menus(g_app_delegate, title);", 'if (!getenv("SMD_LATE_MENU")) build_native_menus(g_app_delegate, title);')
    patch(shell,"static void ensure_app_initialized(", """void sm_late_menu(void) {
    static bool done;
    if (!done && getenv("SMD_LATE_MENU")) {
        done=true;
        build_native_menus(g_app_delegate, @"SimpleMD Blood");
    }
}
static void ensure_app_initialized(""")
    patch("app/native/app.m","void sm_menu_again(const uint8_t *title, size_t n) {",
          "extern void sm_late_menu(void);\nvoid sm_menu_again(const uint8_t *title, size_t n) { sm_late_menu();")
    patch("app/native/measure.inc","static uint64_t start;", "extern void sm_late_menu(void); static uint64_t start;")
    patch("app/native/measure.inc","if (!stage) start = now;", 'if (!stage) start = now; if (stage==6) { fprintf(stderr,"readable %llu\\n",now); sm_late_menu(); }')
    shutil.copy(root/"app/native/paint.inc",stage/"pkg/ui/mac/paint.inc")
    patch(shell,"return [CAMetalLayer layer];","return getenv(\"SMD_PAINT\") ? [CALayer layer] : [CAMetalLayer layer];")
    patch(shell,"return [CAMetalLayer layer];","return getenv(\"SMD_PAINT\") ? [CALayer layer] : [CAMetalLayer layer];")
    patch(metal,"uint32_t ui_metal_upload_image(", """static unsigned upload_photo(unsigned,const uint8_t *,size_t,unsigned,unsigned);
static bool symbol_mask(unsigned,unsigned,const uint8_t *,uint16_t *,uint16_t *);
uint32_t ui_metal_upload_image(""")
    patch(metal,"if (!m || !m->device || !rgba || w == 0", "if (m && !m->device) return upload_photo(image,rgba,len,w,h); if (!m || !m->device || !rgba || w == 0")
    patch(metal,"if (!m->icon_atlas_tex || !bytes", "if ((m->device && !m->icon_atlas_tex) || !bytes")
    patch(metal,"if (!icon_stage_fits(m, pw, ph)) return NULL;", "if (m->device && !icon_stage_fits(m, pw, ph)) return NULL;")
    patch(metal,"if (!icon_upload(m, pw, ph, m->icon_raster_buf, &ax, &ay))", "if (!(m->device ? icon_upload(m,pw,ph,m->icon_raster_buf,&ax,&ay) : symbol_mask(pw,ph,m->icon_raster_buf,&ax,&ay)))")
    patch(metal,"static const AtlasEntry *atlas_lookup_or_raster(",
          "static void mask_rows(bool,unsigned,unsigned,const uint8_t *,size_t,size_t,size_t);\nstatic const AtlasEntry *atlas_lookup_or_raster(")
    patch(metal,"if (!is_color && !m->atlas_tex)", "if (m->device && !is_color && !m->atlas_tex)")
    patch(metal,"if (is_color && !ensure_color_glyph_atlas", "if (m->device && is_color && !ensure_color_glyph_atlas")
    patch(metal,"if (dedicated) {\n        // Freshly", """if (!m->device) {
        if (dedicated) abort();
        mask_rows(is_color, ax, ay, src, scratch_stride, row_bytes, gh);
        if (is_color) {
            m->color_shelf_x=next_sx; m->color_shelf_y=next_sy; m->color_shelf_h=next_sh;
            texture=GLYPH_COLOR_BIT;
        } else {
            m->shelf_x=next_sx; m->shelf_y=next_sy; m->shelf_h=next_sh;
        }
    } else if (dedicated) {
        // Freshly""")
    patch(metal,"UiMetal *ui_metal_create(", '#include "paint.inc"\nUiMetal *ui_metal_create(')
    patch(metal,"m->device = ui_default_device();", 'if (getenv("SMD_PAINT")) return m;\n    m->device = ui_default_device();')
    patch(metal,"m->compact_atlas = true;", "if (!m->device) return m;\n    m->compact_atlas = true;")
    patch(metal,"m->layer = (__bridge CAMetalLayer *)layer;", """if (!m->device) {
        plain=(__bridge CALayer *)layer; m->width_pt=w; m->height_pt=h; m->scale=scale; return;
    }
    m->layer = (__bridge CAMetalLayer *)layer;""")
    patch(metal,"if (!ticket) ticket = m->gpu_serial;", "if (!m->device) return 0; if (!ticket) ticket = m->gpu_serial;")
    patch(metal,"// Without a queue and its permits", """if (!m->device) {
        if (m->headless && !plain) fprintf(stderr,"parts %u %u %u %u %u\\n",quad_count,run_count,stroke_count,image_count,icon_count);
        return draw_page(m,quads,quad_count,runs,run_count,text_bytes,text_len,icons,icon_count,images,image_count,strokes,stroke_count,clips,clip_count);
    }
    // Without a queue and its permits""")
    patch(metal,"if (!ensure_offscreen_rendered(m)) {", "if (!m->device) return ui_metal_save_png(m,path); if (!ensure_offscreen_rendered(m)) {")
    patch(metal,"if (!m || !m->offscreen_tex || !path)", "if (!m || (m->device ? !m->offscreen_tex : !pixels) || !path)")
    for dim, value in [("width","pw"),("height","ph")]:
        key = f"NSUInteger {dim[0]} = m->offscreen_tex.{dim};"
        patch(metal,key,key.replace("= ","= m->device ? ").replace(";",f" : {value};"))
    patch(metal,"[m->offscreen_tex getBytes:px bytesPerRow:bpr", "if (!m->device) memcpy(px,pixels,total); else [m->offscreen_tex getBytes:px bytesPerRow:bpr")
    patch("app/measure.blood","times.push(","if i%20==0 { Bell.mark(40+i.to_u32()) }\n            times.push(")
    patch("app/measure.blood","let start = ui.WindowHost.now_ns()", "Bell.mark(27)\n        let start = ui.WindowHost.now_ns()")
    patch("app/measure.blood",'if mode != "large" {','if mode == "scroll" {')
    patch("app/native/measure.inc","#include <mach/mach.h>","#include <mach/mach.h>\n#include <libproc.h>")
    patch("app/native/measure.inc","struct rusage usage;", """struct rusage_info_v6 energy={0};
    if (proc_pid_rusage(getpid(),RUSAGE_INFO_V6,(rusage_info_t *)&energy)==0)
        fprintf(stderr,"energy %u %llu\\n",stage,energy.ri_energy_nj);
    struct rusage usage;""")


def pictures(root, stage, exe, out):
    for size in [(900,820),(2560,1440)]:
        for theme in ["light","dark"]:
            label=f"{size[0]}-{theme}"
            for cpu in ([False,True] if theme=="light" else [True,False]):
                env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(stage/label))
                if cpu:
                    env.update(SMD_PAINT="1",SMD_ROWS="1")
                result=subprocess.run([exe,"--headless-render",root/"spikes/page/sample.md",out/f"{label}-{cpu}.png",
                    "--width",str(size[0]),"--height",str(size[1]),"--theme",theme],env=env,capture_output=True,text=True)
                if result.returncode:
                    raise RuntimeError((result.returncode,result.stderr[-1500:]))
                if cpu:
                    rows=[list(map(int,l.split()[1:])) for l in result.stderr.splitlines() if l.startswith("paint ")]
                    assert len(rows)==21,result.stderr
                    values=sorted(row[0]/1e6 for row in rows[1:])
                    print(label,os.getloadavg(),[l for l in result.stderr.splitlines() if l.startswith("parts")],
                          statistics.median(values),values[18],flush=True)
            import numpy as np
            from PIL import Image
            with Image.open(out/f"{label}-False.png") as a, Image.open(out/f"{label}-True.png") as b:
                assert a.size==b.size==(size[0]*2,size[1]*2)
                delta=np.max(np.abs(np.asarray(a.convert("RGBA"),dtype=np.int16)-np.asarray(b.convert("RGBA"),dtype=np.int16)),axis=2)
                print("pixels differing, above two, peak",np.count_nonzero(delta),np.count_nonzero(delta>2),delta.max(),flush=True)


        note=stage/"edit.md"
        raw=str(stage/"old.bgra")
        for test in ["base","letter","scroll"]:
            # A short line keeps every other line fixed on insertion.
            note.write_text("The cabin stood by a lake.\n\n"*6+"A cabin"+("s" if test=="letter" else "")+"\n\n"+("The cabin stood by a lake.\n\n"*160))
            env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(stage/"private"),SMD_PAINT="1")
            if test=="base": env["SMD_SAVE"]=raw
            else: env.update(SMD_BEFORE=raw,SMD_ROWS="1")
            if test=="scroll": env["SMD_SCROLL"]="1"
            result=subprocess.run([exe,"--headless-render",note,stage/"edit.png","--width",str(size[0]),"--height",str(size[1]),
                "--theme","light","--scroll","126" if test=="scroll" else "84"],env=env,capture_output=True,text=True)
            if result.returncode: raise RuntimeError((test,result.stderr[:500],result.stderr[-500:]))
            if test!="base":
                samples=[l.split() for l in result.stderr.splitlines() if l.startswith("paint ")]
                values=sorted(int(l[1])/1e6 for l in samples[1:])
                print(test,size,samples[0][2:],statistics.median(values),values[18],flush=True)


def windows(root, stage, exe, out):
    report=(out/"windows.txt").open("w")
    print("load",os.getloadavg(),file=report,flush=True)
    results = {}
    for mode,pairs,other in [("cold",20,"paint"),("cold",20,"menus"),("scroll",3,"paint")]:
        src = root/"spikes/page/sample.md" if mode=="cold" else stage/"5.md"
        (stage/"steps").write_text(f"{mode} {src}")
        for i in range(pairs):
            for which in (["metal",other] if i%2==0 else [other,"metal"]):
                label=f"{mode}-{other}-{i}-{which}"
                path=out/(label+".log")
                env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(stage/label),SMD_REPORT=str(path))
                if which=="paint": env["SMD_PAINT"]="1"
                if which=="menus": env["SMD_LATE_MENU"]="1"
                subprocess.run([root/"tools/proofs",exe,"paint_window.py"],env=env,check=True)
                log=path.read_text()
                marks,energy,frames={},{},[]
                for line in log.splitlines():
                    v=line.split()
                    if not v: continue
                    if v[0]=="spawn": spawn=int(v[1])
                    if v[0]=="readable": launch=(int(v[1])-spawn)/1e6
                    if v[0]=="mark": marks.setdefault(int(v[1]),list(map(float,v[2:])))
                    if v[0]=="energy": energy[int(v[1])]=int(v[2])
                    if v[0]=="frame": frames.append(int(v[1])/1e6)
                assert "command buffer failed" not in log and "dropped" not in log,log[-900:]
                if mode=="cold":
                    row=[launch]+[marks[k][0] for k in (23,15,16,18,19,22,6)]
                else:
                    assert len(frames)==120
                    row=[max(marks[k][1] for k in [8,40,60,80,100,120,140]),marks[12][1],sorted(frames)[113],sum(t>1000/120 for t in frames),
                         marks[8][3]-marks[27][3],marks[12][3]-marks[11][3],
                         (energy[8]-energy[27])/1e6,(energy[12]-energy[11])/1e6]
                print(label,round(os.getloadavg()[0],2),*[round(x,3) for x in row],file=report,flush=True)
                results.setdefault((mode,other,which),[]).append(row)
        for which in ["metal",other]:
            print("median",mode,other,which,[round(statistics.median(v),3) for v in zip(*results[mode,other,which])],file=report,flush=True)
        print("paired delta",statistics.median(b[0]-a[0] for a,b in zip(results[mode,other,"metal"],results[mode,other,other])),file=report,flush=True)
