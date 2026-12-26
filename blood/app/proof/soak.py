"""Run via soak.py SECONDS under mac-slot. Every hundredth repaint checks every byte."""
import os
import shutil
import subprocess
import tempfile
import sys
from pathlib import Path


def install(app,stage,patch):
    patch("native.blood","fn start(", 'fn until(deadline: u64) = "sm_until"\n    fn start(')
    patch("editor_measure.blood",'    if mode == "documents"',(app/"proof/soak.in").read_text()+'    if mode == "documents"')
    paint = stage/"pkg/ui/mac/paint.inc"
    text = paint.read_text()
    assert 'if (getenv("SMD_CHECK_PAINT"))' in text
    # Keep the comparison buffer for the whole run. A freed 11.3 MiB
    # reference sometimes stays charged to the task until memory pressure.
    text = text.replace("uint8_t *ref=calloc(1,size);", """
        static uint8_t *ref;
        static size_t room;
        if (!ref) { ref=malloc(size); room=size; }
        if (!ref || size!=room) abort();
        memset(ref,0,size);""").replace("        free(ref);","")
    paint.write_text(text.replace('if (getenv("SMD_CHECK_PAINT"))', '''static unsigned frames;
    if (++frames%100==0) {
        fprintf(stderr,"checked %u\\n",frames);
    }
    if (frames%100==0)'''))


def run(app,exe,seconds):
    with tempfile.TemporaryDirectory(dir=exe.parent) as folder:
        root = Path(folder)/"session-proof"
        root.mkdir()
        shutil.copy(app.parent/"spikes/page/moon.png",root)
        lines = []
        for i,name in enumerate(["edit","oak","elm"]):
            note = root/(name+".md")
            note.write_text("note" if not i else (f"# {name}\n\n![Moon](moon.png)\n\n"+"A trail by the lake. "*12+"\n\n")*12)
            lines.append(f"open {note}")
            if not i: lines.append("menu 51")
        steps = root/"steps"
        steps.write_text("\n".join(lines+[f"measure soak {seconds}","menu 7","quit?"]))
        print("load",os.getloadavg(),flush=True)
        env=dict(os.environ,SIMPLEMD_BLOOD_DRAW="cpu",SIMPLEMD_BLOOD_HOME=folder+"/prefs",SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
        with subprocess.Popen([exe,"--headless-drive",steps],env=env,text=True,stderr=subprocess.PIPE) as proc:
            samples = []
            checked = 0
            for line in proc.stderr:
                print(line.strip(),flush=True)
                v = line.split()
                if line.startswith("mark ") and int(v[1])>=60: samples.append(float(v[3]))
                if line.startswith("checked "): checked=int(v[1])
            assert proc.wait()==0 and checked>0
            if seconds>60:
                assert len(samples)>=seconds//10-5
                print("MiB",min(samples),max(samples),"spread",max(samples)-min(samples),flush=True)
                assert max(samples)-min(samples)<=2

if __name__=="__main__":
    assert os.environ["MAC_SLOT_HELD"]
    app=Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable,"-B",app/"proof/editor_measure.py","soak"],check=True)
    run(app,app.parent/"build/soak",int(sys.argv[1]))
