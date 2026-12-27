"""Run through mac-slot and tools/when-free. Use private notes and an inactive window."""
from collections import Counter, defaultdict
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import statistics
from instrument import candidate

assert os.environ.get("MAC_SLOT_HELD")
root = Path(__file__).resolve().parents[2]
app = root/"app"
cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
subprocess.run([app/"alone","check","app"],check=True)
with candidate(cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]) as stage:
    shutil.copy(app/"proof/commands.in",stage/"app/commands.blood")
    def patch(file, old, new):
        path = stage/"app"/file
        with path.open(newline="") as f: s = f.read()
        assert old in s
        with path.open("w",newline="") as f: f.write(s.replace(old,new,1))
    patch("native.blood","fn start(", 'fn walk(routes: [u8]) = "sm_walk"\n    fn start(')
    with (stage/"app/native/app.m").open("a") as native:
        native.write('\n#include "walk.inc"\n')
    patch("drive.blood",'if what == "play-keys"', '''if what == "benchmark" { return measure_commands(id,mut papers,jobs,news,io) }
        if what == "play-keys"''')
    subprocess.run([root/"bloodw","build","app.main","--release","-o","probe"],cwd=stage,check=True)
    paths = []
    for name,size in [("First",100000),("Second",100000),("Search",5000000)]:
        path = stage/(name+".md")
        para = "## A heading\n\n"+"The cabin stood at the far side of the lake. "*10+"\n\n"
        if name!="Search": para = para.replace("A heading",name)
        path.write_text((para*(size//len(para)+1))[:size])
        paths.append(path)
    steps = stage/"steps"
    steps.write_text("".join(f"open {p}\n" for p in paths)+"benchmark\n")
    print("load",os.getloadavg(),flush=True)
    result = subprocess.run([stage/"probe","--window-drive",steps],text=True,capture_output=True,
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(stage/"settings"),SIMPLEMD_BLOOD_EDIT_ONLY=str(stage)),timeout=12)
    print(result.stderr)
    result.check_returncode()
    assert "dropped" not in result.stderr and "command buffer failed" not in result.stderr
    times = defaultdict(list)
    routes = Counter()
    for line in result.stderr.splitlines():
        if line.startswith("timing "):
            _,key,submit,gpu = line.split()
            times[key].append((int(submit)/1e6,int(gpu)/1e6))
        if line.startswith("command "):
            routes[line.split()[1]]+=1
    bindings = set()
    labels = {}
    for line in result.stderr.splitlines():
        if line.startswith("binding "):
            _,tag,action,key,mods = line.split()
            bindings.add((action,key,int(mods)))
        if line.startswith("command "):
            _,route,tag,label = line.split(" ",3)
            labels[int(tag)] = label
    cmd, option, control = 1<<20, 1<<19, 1<<18
    for action,key,mods in [("hide:","h",cmd), ("hideOtherApplications:","h",cmd|option),
                            ("toggleFullScreen:","f",cmd|control), ("performMiniaturize:","m",cmd)]:
        assert (action,key,mods) in bindings, action
    for action in ("unhideAllApplications:", "orderFrontStandardAboutPanel:", "performZoom:", "arrangeInFront:"):
        assert any(a==action for a,_,_ in bindings), action
    assert labels[56]=="Source Line Numbers" and labels[58]=="Wrap Source Lines"
    assert labels[193]=="Top and Bottom Panes" and labels[194]=="Show Tab Sidebar"
    print("menu",routes)
    assert routes["shortcut"] and routes["palette"] and not routes["missing"]
    for key,n in [("tab",20),("literal",3),("pattern",3)]:
        assert len(times[key])==n
        for phase,values in zip(["submit","fence"],zip(*times[key])):
            print(key,phase,statistics.median(values),max(values))
