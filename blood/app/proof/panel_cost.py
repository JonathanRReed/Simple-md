"""Time 12 headless CPU submissions per transition in a long note, alternating builds."""
import hashlib
import os
from pathlib import Path
import statistics
import sys
import subprocess
import tempfile
from instrument import candidate

assert os.environ["MAC_SLOT_HELD"]
root = Path(__file__).resolve().parents[2]
if "p.panel_motion()" not in (root/"app/pane.blood").read_text():
    if "--preview-hook" not in sys.argv:
        raise SystemExit("Pane.draw has no panel_motion call. Use --preview-hook to time the proposed drawing call.")
    print("Preview of the pending Pane.draw hook. The shipping path is not wired yet.",flush=True)
cache = Path(os.getenv("SIMPLEMD_BLOOD_ROOT", Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror = cache/hashlib.sha1(str(root/"app").encode()).hexdigest()[:12]
subprocess.run([root/"app/alone", "check", "app"], check=True)
bins = [root/"build"/("panel-"+which) for which in ("before","after")]
for index, exe in enumerate(bins):
    with candidate(mirror) as stage:
        if index == 0:
            for path in ("motion.blood","tabs.blood","main.blood","settings.blood","native/tabs.inc",
                         "native/settings.inc","native/app_menus.inc","native/toolbar.inc"):
                (stage/"app"/path).write_bytes(subprocess.check_output(
                    ["git","show","5587cc61:blood/app/"+path],cwd=root))
        # Copy only the drawing routine into the benchmark. The lead adds
        # the call at the final submission point in the shared pane file.
        pane = (stage/"app/pane.blood").read_text()
        if not index and "p.panel_motion()" in pane:
            with (stage/"app/motion.blood").open("a") as out:
                out.write("\nfn Pane.panel_motion(mut p:Pane) {}\n")
        start = pane.index("pub fn Pane.draw(")
        draw = pane[start:pane.index("\n}",start)+2].replace("Pane.draw(","Pane.bench_draw(")
        chip = pane.index("priv fn Pane.draw_chip(")
        draw += "\n" + pane[chip:pane.index("\n}",chip)+2]
        draw = draw.replace(".draw_chip(", ".bench_chip(")
        if index and "p.panel_motion()" not in draw:
            location = "    let shown = p.stage.show(p.host, flags) != 0"
            assert draw.count(location)==1
            draw = draw.replace(location,"    p.panel_motion()\n"+location)
        main = stage/"app/main.blood"
        source = main.read_text()
        run = "code = drive(s, id, mut papers, jobs, news, io)"
        assert source.count(run)==1
        main.write_text(source.replace(run,run+"""
            if code==0 && std.sys.Env.var_non_empty("PANEL_COST").is_some() {
                let bench=std.hot.box_take<Desk>(id)
                let k=bench.driver_pane()
                let recent=bench.office.settings.recent.clone()
                let times:Vec<u64>=[]
                for i in 1..13u64 {
                    let t=1000+i*16
                    bench.panes[k].motion.clock=.Some(t)
                    let start=ui.WindowHost.now_ns()
                    let _=bench.panes[k].animate(t,true)
                    bench.panes[k].bench_draw(recent,ui.PRESENT_OFFSCREEN | 6)
                    let host=bench.panes[k].host
                    let token=ui.WindowHost.gpu_fence(host,0)
                    while token!=0 { token=ui.WindowHost.gpu_fence(host,token) }
                    times.push(ui.WindowHost.now_ns()-start)
                    let stage:view Stage=bench.panes[k].stage
                    let rule=std.simd.f32x4.to_array(stage.quads[stage.quads.len()-1].rect)
                    std.sys.Stdio.eprintln("rule ${rule[0]} ${rule[2]} ${rule[3]}")
                }
                for n in times { std.sys.Stdio.eprintln("submission $n") }
                std.hot.box_put<Desk>(id,move bench)
            }
        """)+"\n"+draw+"\n")
        subprocess.run([root/"bloodw","build","app.main","--release","-o",exe],cwd=stage,check=True)

print("load",os.getloadavg(),flush=True)
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()
    note=home/"Long.md"
    note.write_text("# Pier\n\n"+("The ferry crosses at noon, with another trip at sunset.\n\n"*18000))
    steps=home/"steps"
    print("bytes",note.stat().st_size,flush=True)
    for tag,close in ((34,34),(84,187)):
        for leaving in (False,True):
            times=[[],[]]
            steps.write_text(f"open {note}\nreader-idle\nmotion-time 500\n"+
                (f"menu {tag}\n" if leaving else "")+f"motion-time 1000\nmenu {close if leaving else tag}\nreader-idle\n")
            for i in range(5):
                for j in (i%2,1-i%2):
                    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),
                             SIMPLEMD_BLOOD_DRAW="cpu",SIMPLEMD_BLOOD_TEST_REDUCE="0",PANEL_COST="1")
                    res=subprocess.run([bins[j],"--headless-drive",steps],env=env,timeout=18,capture_output=True,text=True)
                    samples=[int(line.split()[1])/1e6 for line in res.stderr.splitlines() if line.startswith("submission ")]
                    assert not res.returncode and len(samples)==12,(res.returncode,res.stderr[-500:])
                    if j:
                        rules=[list(map(float,line.split()[1:])) for line in res.stderr.splitlines()
                               if line.startswith("rule ")]
                        assert len(rules)==12
                        for frame,(x,width,height) in enumerate(rules,1):
                            remaining=(1-frame*16/200)**3
                            fraction=remaining if leaving else 1-remaining
                            expected=244*fraction-1 if tag==34 else 860-430*fraction
                            assert abs(x-expected)<.01 and width==1 and height==700,(tag,leaving,frame,x,expected,width,height)
                    times[j].extend(samples)
            for j,values in enumerate(times):
                print(tag,"closing" if leaving else "opening",bins[j].name,
                      "median",statistics.median(values),"p95",sorted(values)[56],"max",max(values),
                      "over 16.67ms",sum(x>1000/60 for x in values),flush=True)
print("load",os.getloadavg())
