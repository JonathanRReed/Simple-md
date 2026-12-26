"""Instrumented reader and bare AppKit window. All inputs and profiles are disposable."""
import os
from pathlib import Path
import statistics
import subprocess

def measure(root, stage, exe, report):
    bare = stage/"bare"
    src = (root/"spikes/glass/start.m").read_text()
    src = src.replace("880,600","900,820").replace("1760,1200","1800,1640")
    src = src.replace("styleMask:15","styleMask:(15|NSWindowStyleMaskFullSizeContentView)")
    src = src.replace("[w orderFrontRegardless]", "w.level=NSNormalWindowLevel-1; [w orderBack:nil]")
    src = src.replace("spin(1.0)","spin(0.02)")
    (stage/"bare.m").write_text(src)
    subprocess.run(["clang","-O2","-fobjc-arc",stage/"bare.m","-framework","AppKit",
                    "-framework","Metal","-framework","QuartzCore","-o",bare],check=True)
    gate = root/"tools/when-free"
    sample = root/"spikes/page/sample.md"
    def run(steps, label, replace=False):
        (stage/"steps").write_text(steps)
        env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(stage/label))
        env.pop("SMD_REPLACE_LAYER",None)
        if replace: env["SMD_REPLACE_LAYER"]="1"
        result = subprocess.run([gate,exe,"--window-drive",stage/"steps"],capture_output=True,
            text=True,env=env)
        (report/(label+".log")).write_text(result.stderr)
        if result.returncode or "command buffer failed" in result.stderr or "dropped" in result.stderr:
            raise RuntimeError(result.stderr[-900:])
        marks = {}
        times = []
        for line in result.stderr.splitlines():
            if line.startswith("switch "): times.append(int(line.split()[1])/1e6)
            if line.startswith("owners "): print(label,line,flush=True)
            if line.startswith("mark "):
                _,key,*values=line.split()
                marks.setdefault(int(key),list(map(float,values)))
        if times:
            assert len(times)==20
            print("switch",label,"median",statistics.median(times),"p95",sorted(times)[18],"under 8",sum(x<8 for x in times),flush=True)
        return marks

    def baseline():
        output = subprocess.check_output([gate,bare,"m","2"],text=True)
        return [float(next(x for x in output.splitlines() if x.startswith(key)).split(" ms")[0].split()[-1])
                for key in ["window object","GPU finished"]]
    if os.getenv("READER_LAYER_TRIAL"):
        notes = [stage/f"sample{i}.md" for i in range(10)]
        for note in notes: note.write_bytes(sample.read_bytes())
        files = "\n".join(map(str,notes))
        for i in range(3):
            for replace in ([False,True] if i%2==0 else [True,False]):
                label = f"replace-{replace}-{i}"
                marks = run(f"tabs {files}",label,replace)
                print(label,os.getloadavg(),marks[12][1:3],flush=True)
        return
    rows = []
    for i in range(20):
        if i%2==0: base = baseline()
        marks = run(f"cold {sample}",f"start{i}")
        if i%2: base = baseline()
        row = [*base,marks[24][0],marks[25][0],marks[16][0],marks[6][0]]
        print("pair",i,os.getloadavg()[0],*row,flush=True)
        rows.append(row)
    print("ms bare window, bare fence, app before window, app window, before renderer, text fence",
          [statistics.median(v) for v in zip(*rows)],flush=True)
    print("paired median fence gap",statistics.median(r[-1]-r[1] for r in rows),
          "under 120",sum(r[-1]<120 for r in rows),flush=True)
    notes = [stage/f"sample{i}.md" for i in range(10)]
    for note in notes: note.write_bytes(sample.read_bytes())
    for i in range(3):
        for count in ([1,10] if i%2==0 else [10,1]):
            files = "\n".join(map(str,notes[:count]))
            marks = run(f"tabs {files}",f"tabs{count}-{i}")
            print("tabs",count,i,"load",os.getloadavg(),"footprint, graphics MiB",
                  marks[12][1:3],"after dropping hidden layout",marks[26][1:3],flush=True)
        marks = run(f"scroll {stage/'5.md'}",f"scroll{i}")
        print("5 MB at rest",marks[12][1:3],flush=True)
