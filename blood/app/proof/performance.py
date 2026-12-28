"""Run from blood under mac-slot. Instrument the release mirror, never an installed app."""
from pathlib import Path
import hashlib
import os
import subprocess
import tempfile
import time
from performance_gate import controls, footprint, idle, percentile, readable, typing, under

assert os.environ["MAC_SLOT_HELD"]
root=Path.cwd()
app=root/"app"
cache=Path(os.getenv("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror=cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
exe=mirror/"performance"
patches={}
def patch(name,old,new):
    path=mirror/"app"/name
    text=path.read_bytes().decode()
    patches.setdefault(path,text)
    assert text.count(old)==1,old
    path.write_text(text.replace(old,new))

def build():
    subprocess.run([app/"alone","check","app"],check=True)
    try:
        patch("native.blood","    fn login_launch()",'''    fn receipt(kind:u32,path:[u8],size:u64,work:u64) = "sm_receipt"
    fn login_launch()''')
        patch("native/app.m","#include <fcntl.h>",r'''#include <fcntl.h>
#include <libproc.h>
#include <sys/resource.h>
void sm_receipt(uint32_t kind,const uint8_t *path,size_t n,uint64_t size,uint64_t work) {
    if (kind==6) {
        // The headless host can have no NSApplication and thus no blocking pump.
        uint64_t now=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
        if (size>now) usleep((useconds_t)((size-now)/1000));
    } else if (kind==3) {
        struct rusage_info_v2 usage={0};
        if (proc_pid_rusage(getpid(),RUSAGE_INFO_V2,(rusage_info_t *)&usage)) abort();
        fprintf(stderr,"usage %d %llu %llu %llu %llu\n",getpid(),clock_gettime_nsec_np(CLOCK_UPTIME_RAW),
            usage.ri_user_time+usage.ri_system_time,usage.ri_interrupt_wkups,usage.ri_phys_footprint);
    } else {
        struct timespec cpu;
        clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&cpu);
        fprintf(stderr,"event %llu %u %llu %llu %llu %.*s\n",clock_gettime_nsec_np(CLOCK_UPTIME_RAW),
            kind,size,work,cpu.tv_sec*1000000ull+cpu.tv_nsec/1000,(int)n,path);
    }
}''')
        patch("drive.blood","priv fn Pane.first_live(",'''fn Pane.visible_wharf(p:Pane) -> bool {
    for block in p.page.blocks {
        let shown:view page.Shown=block.laid.shown
        if !shown.plain(0,shown.here()).contains("Wharf") { continue }
        for row in block.laid.rows {
            for run in p.stage.seen.words {
                if run.text==row.text && run.line==row.line && run.base>0.0 && run.base<p.h { return true }
            }
        }
    }
    false
}
priv fn Pane.first_live(''')
        patch("desk.blood","    if p.path!=path { p.drop_pictures() }",
              "    Mac.receipt(0,path,0,0)\n    if p.path!=path { p.drop_pictures() }")
        patch("desk.blood","            p.draw(recent, if moving { 7 } else { 6 } | off | sync)",'''            p.draw(recent, if moving { 7 } else { 6 } | off | sync)
            if p.ready && at.is_some() && !p.stage.runs.is_empty() {
                if p.editor.client==0 && p.visible_wharf() { Mac.receipt(5,p.path,0,0) }
                Mac.receipt(if p.part { 2 } else { 1 },p.path,p.page.len,p.page.made)
            }''')
        patch("drive.blood",'        if what=="reader-idle" || what=="notice-idle" {','''        if what=="sample" {
            for _ in 0..6 {
                let until=ui.WindowHost.now_ns()+80_000_000
                Mac.receipt(3,"",0,0)
                let _=round(id,mut papers,jobs,news,io,0)
                Mac.pump(0.08)
                Mac.receipt(6,"",until,0)
            }
            continue
        }
        if what=="reader-idle" || what=="notice-idle" {''')
        patch("drive.blood",'        "in-read" =>','''        "active-mode" => {
            let editor:view Editor=d.panes[k].editor
            return editor.client!=0 && editor.live==(rest=="59") && editor.split==(rest=="84")
        }
        "in-read" =>''')
        patch("drive.blood","        let ok = d.play(mut at, mut papers, what, rest, jobs)",
              "        Mac.receipt(4,what,0,0)\n        let ok = d.play(mut at, mut papers, what, rest, jobs)")
        subprocess.run([root/"bloodw","build","app.main","--release","-o","performance"],cwd=mirror,check=True)
    finally:
        for path,text in patches.items():
            path.write_text(text)

cpu={}
def run(commands,files=(),private=None):
    steps=home/"steps"
    steps.write_text("\n".join(commands))
    start=time.clock_gettime_ns(time.CLOCK_UPTIME_RAW)
    p=subprocess.run([exe,"--headless-drive",steps,*files],env=private or env,capture_output=True,text=True,timeout=30)
    assert not p.returncode,(commands[:3],p.stderr[-800:])
    events,usage,actions,frames=[],[],[],[]
    for line in p.stderr.splitlines():
        if line.startswith("event "):
            _,stamp,kind,size,work,us,name=line.split(" ",6)
            cpu[int(stamp)]=int(us)
            stamp=int(stamp)
            if kind in ("4","5"):
                actions.append((stamp,name if kind=="4" else "visible "+name))
            else:
                events.append((stamp,"arrival" if kind=="0" else "readable",name))
                if kind!="0":
                    frames.append((stamp,name,int(kind),int(size),int(work)))
        if line.startswith("usage "):
            usage.append(tuple(map(int,line.split()[1:])))
    return start,events,frames,actions,usage

def durations(frames,actions,action):
    samples=[]
    for i,(start,name) in enumerate(actions):
        if name!=action:
            continue
        end=actions[i+1][0] if i+1<len(actions) else float("inf")
        first=next((frame for frame in frames if start<=frame[0]<end),None)
        assert first,(action,i,start,end,frames[-3:])
        samples.append(((first[0]-start)/1e6,first))
    return samples

def measure():
    notes=[home/f"Note{i}.md" for i in range(5)]
    block="Ferry terminal. "+"A bright morning. "*4+"\n\n"
    for i,note in enumerate(notes):
        note.write_text(f"# Wharf{i}\n\n"+(block*1200)[:99990])
    cold,warm,large=[],[],[]
    for i in range(20):
        start,events,frames,actions,_=run(["at Wharf0",f"open {notes[1]}","at Wharf1"],[notes[0]])
        assert actions[0][1]=="visible "+str(notes[0]) and ("visible "+str(notes[1])) in [key for _,key in actions]
        cold.append(readable(events,0,start,str(notes[0])))
        warm.append(readable(events,0,next(t for t,key in actions if key=="open"),str(notes[1])))
    print("cold, warm p95 ms",percentile(cold),percentile(warm),flush=True)
    assert under(cold,800) and under(warm,150)
    big=home/"Long.md"
    for i in range(20):
        lead=["# Wharf","---\ntitle: Route\n---\n\nWharf","Wharf","- Wharf","Wharf\n===","[stop]: /pier\n\nWharf"][i%6]+"\n\n"
        big=home/f"Long{i}.md"
        big.write_text(lead+(block*230000)[:20_000_000-len(lead)])
        assert big.stat().st_size==20_000_000
        _,events,frames,actions,_=run([f"open {big}","at Ferry"])
        assert actions[1][1]=="visible "+str(big),(lead,actions[:4])
        big.unlink()
        large.append(readable(events,0,actions[0][0],str(big)))
        first=frames[0]
        assert first[2]==2 and 0<first[3]<=48000 and 0<first[4]<200,first
        assert any(f[2]==1 and f[3]==20_000_000 for f in frames)
    print("20 MB p95 ms",percentile(large),flush=True)
    assert under(large,200)
    _,_,_,_,usage=run(["reader-idle","sample",*[f"open {n}" for n in notes[1:]],"reader-idle","sample"],[notes[0]])
    assert len(usage)==12 and usage[5][1]-usage[0][1]>=390_000_000 and usage[-1][1]-usage[6][1]>=390_000_000
    one,five=[footprint([(r[0],r[4]) for r in group]) for group in (usage[:6],usage[6:])]
    print("footprint bytes",one,five,"idle CPU s and wakeups/s",idle(usage[0][:4],usage[5][:4]),flush=True)
    assert 0<one<200_000_000 and (five-one)/4<25_000_000
    for mode in ([],["menu 59"]):
        state="active-mode 59" if mode else "in-read"
        _,_,frames,actions,_=run([*mode,state,f"open {notes[1]}",*mode,state,
                                   *(["menu 108",state,"menu 109",state]*11)],notes[:1])
        switches=durations(frames,[(t,k) for t,k in actions if not k.startswith("visible ")],"menu")[-22:]
        assert [row[1][1] for row in switches]==[str(n) for n in notes[:2]]*11
        times=[row[0] for row in switches]
        print("switch",mode,percentile(times),flush=True)
        assert under(times,50)

def keystrokes():
    part="Ferry to **Shore** and a [boat](#pier). "+"Plain words. "*4+"\n\n"
    for mode in (51,59,84):
        for position in ("start","middle","end"):
            cases=[]
            for length in (0,100000):
                body=(part*1200)[:length]
                # Each run ends with edited text. Never let the next launch restore it.
                case=home/f"case-{mode}-{position}-{length}"/"session-proof"
                case.mkdir(parents=True)
                local=case/"profile"
                local.mkdir()
                (local/"config").write_bytes((profile/"config").read_bytes())
                private=dict(env,HOME=str(case),SIMPLEMD_BLOOD_EDIT_ONLY=str(case),SIMPLEMD_BLOOD_HOME=str(local))
                note=case/f"Edit{mode}-{length}-{position}.md"
                note.write_text(body)
                at={"start":0,"middle":length//2,"end":length}[position]
                expected=(body[:at]+"x"*40+body[at:]).replace(" ","␠").replace("\n","␊")
                _,_,frames,actions,_=run([f"menu {mode}",f"active-mode {mode}",f"writing-select {at} {at}",*["type x"]*40,
                                          "source-bytes "+expected],[note],private)
                samples=durations(frames,actions,"type")
                times=[ms for ms,_ in samples]
                us=[cpu[row[0]]-cpu[start] for (_,row),start in zip(samples,[t for t,k in actions if k=="type"])]
                assert len(us)==40 and all(t>=0 for t in us)
                cases.append(percentile(times))
                print("typing",mode,position,length,"CPU us",percentile(us),"p95 ms",cases[-1],flush=True)
                assert note.read_text()==body
            control,large=cases
            # An offscreen frame has no refresh rate. Use the stricter 120 Hz budget.
            assert typing((large,large,False),(control,control,False),1000/120,40)[1],cases

if __name__=="__main__":
    print("load",os.getloadavg(),flush=True)
    controls()
    build()
    with tempfile.TemporaryDirectory() as tmp:
        home=Path(tmp).resolve()/"session-proof"
        home.mkdir()
        profile=home/"profile"
        profile.mkdir()
        (profile/"config").write_text("autosave=false\nui-motion=off\nspellcheck=false\n")
        env=dict(os.environ,HOME=str(home),SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_DRAW="cpu")
        measure()
        keystrokes()
