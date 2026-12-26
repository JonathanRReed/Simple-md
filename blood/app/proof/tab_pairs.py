"""All ordered pairs among ten tabs, through submission or the Metal fence."""
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile


def install(tabs):
    # Walk each directed edge of the complete graph once.
    links = [[j for j in range(10) if i!=j] for i in range(10)]
    stack,route = [9],[]
    while stack:
        if links[stack[-1]]: stack.append(links[stack[-1]].pop())
        else: route.append(stack.pop())
    assert len(set(zip(route,route[1:])))==90 and route[0]==route[-1]==9
    tabs=tabs.replace("for i in 0..20u64 {",f"let route: [u64;90] = {route[1:]}\n            for i in 0..270u64 {{")
    tabs=tabs.replace("let k = i%10","let k = route[i%90]")
    tabs=tabs.replace("Mac.front(next)","Mac.front(next)\n                let front = ui.WindowHost.now_ns()-start")
    tabs=tabs.replace('eprintln("switch $elapsed")','eprintln("switch $elapsed $front")\n                if i%10==9 { Bell.mark(41) }')
    return tabs.replace("0.02)","0.003)")


def run():
    root = Path(__file__).resolve().parents[2]
    out = Path(sys.argv[1]).resolve()
    assert os.environ["MAC_SLOT_HELD"]
    sample=(root/"spikes/page/sample.md").read_text()
    notes=[out/f"tab{i}.md" for i in range(10)]
    for i,note in enumerate(notes): note.write_text(f"# Trail {i}\n\n"+sample)
    (out/"steps").write_text("tabs "+"\n".join(map(str,notes)))
    label="inactive" if os.getenv("SMD_TAB_CONTROL") else "native"
    with (out/f"{label}.txt").open("w") as report:
        for backend in ("cpu","metal"):
            log=out/f"{label}-{backend}.log"
            with tempfile.TemporaryDirectory(dir=out) as folder:
                env=dict(os.environ,SIMPLEMD_BLOOD_HOME=folder,SMD_REPORT=str(log),SIMPLEMD_BLOOD_DRAW=backend)
                if label=="native": env["SMD_SELECT_TAB"]="1"
                else: env.pop("SMD_SELECT_TAB",None)
                subprocess.run([root/"tools/proofs",out/"probe","paint_window.py"],env=env,check=True)
            lines=log.read_text().splitlines()
            assert not any("dropped" in l or "command buffer failed" in l for l in lines)
            ms=[int(l.split()[1])/1e6 for l in lines if l.startswith("switch ")]
            front=[int(l.split()[2])/1e6 for l in lines if l.startswith("switch ")]
            mem=[float(l.split()[3]) for l in lines if l.startswith(("mark 26 ","mark 41 "))]
            assert len(ms)==270 and len(mem)==28
            chosen=[lines[i-1] for i,l in enumerate(lines) if l.startswith("switch ")]
            if label=="native": assert chosen.count("selected 1")==270
            print(backend,os.getloadavg(),"selected",chosen.count("selected 1"),"median",statistics.median(ms),"p95",sorted(ms)[256],
                  "front p95",sorted(front)[256],"rest",mem[0],"max",max(mem),file=report,flush=True)


if __name__=="__main__": run()
