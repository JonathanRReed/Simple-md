"""Hold a real worker at a filesystem call or the final parse. No installed app or window."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
from instrument import candidate

assert os.getenv("MAC_SLOT_HELD")
root=Path.cwd()
app=root/"app"
project=Path(os.getenv("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))
mirror=project/"cache/alone"/hashlib.sha1(str(app).encode()).hexdigest()[:12]
print("load",os.getloadavg(),flush=True)
subprocess.run([app/"alone","check","app"],check=True)
with candidate(mirror) as stage:
    def patch(name,old,new):
        f=stage/"app"/name
        data=f.read_bytes().decode()
        assert data.count(old)==1,old
        f.write_text(data.replace(old,new))
    patch("native/app.m",'#include "links.inc"',r'''
static atomic_int gateState, gateArm;
void sm_barrier_pause(uint32_t kind) {
    const char *mode=getenv("SIMPLEMD_TEST_BARRIER");
    if (!mode) return;
    int want=atoi(mode);
    if (want==4) {
        if (kind!=3 || !atomic_load(&gateArm)) return;
    } else if (want!=(int)kind) return;
    if (atomic_exchange(&gateState,1)) return;
    for (int i=0;i<3000;i++) {
        if (atomic_load(&gateState)==2) return;
        usleep(1000);
    }
    atomic_store(&gateState,3);
}
uint32_t sm_gate(uint32_t release) {
    if (release==2) { atomic_store(&gateArm,1); return 0; }
    return release ? atomic_exchange(&gateState,2) : atomic_load(&gateState);
}
#include "links.inc"''')
    patch("native/links.inc","        if (fstatat(fd,part,","        sm_barrier_pause(1);\n        if (fstatat(fd,part,")
    patch("native/links.inc","        int next = openat(fd,part,","        sm_barrier_pause(2);\n        int next = openat(fd,part,")
    patch("native.blood","    fn wake()",'''    fn pause_worker(kind:u32) = "sm_barrier_pause"
    fn wake()''')
    patch("native.blood","    fn login_launch()",'    fn gate(release:u32) -> u32 = "sm_gate"\n    fn login_launch()')
    patch("desk.blood","        p.checking = n.part","""        if !p.ready || p.part {
            assert p.theme.reading_face==3 && p.theme.size==23.0
        }
        p.checking = n.part""")
    patch("work.blood","    let tree = markdown.parse_all","    Bell.pause_worker(3)\n    let tree = markdown.parse_all")
    patch("drive.blood",'        if what=="web-idle" {','''        if what=="hold-second" {
            let _=Mac.gate(2)
            let d=std.hot.box_take<Desk>(id)
            let before=ui.WindowHost.now_ns()
            assert d.play(mut at,mut papers,"open",rest.clone(),jobs)
            std.hot.box_put<Desk>(id,move d)
            while Mac.gate(0)==0 {
                let _=round(id,mut papers,jobs,news,io,0)
                assert ui.WindowHost.now_ns()-before<1_000_000_000
            }
            // Wait past the 32 ms blank-frame grace so a slow second file clears the old note.
            let waited=ui.WindowHost.now_ns()
            while ui.WindowHost.now_ns()-waited<55_000_000 {
                let _=round(id,mut papers,jobs,news,io,10)
            }
            let after=std.hot.box_take<Desk>(id)
            let k=after.driver_pane()
            assert !after.panes[k].dirty && !after.panes[k].ready && after.panes[k].checking
            assert after.panes[k].stage.seen.words.is_empty()
            assert Mac.gate(1)==1
            std.hot.box_put<Desk>(id,move after)
            settle(id,mut papers,jobs,news,io)
            continue
        }
        if what=="hold" {
            let d=std.hot.box_take<Desk>(id)
            let links=rest=="links"
            let before=ui.WindowHost.now_ns()
            assert d.play(mut at,mut papers,if links { "menu" } else { "open" },if links { "98" } else { rest.clone() },jobs)
            std.hot.box_put<Desk>(id,move d)
            while Mac.gate(0)==0 {
                let _=round(id,mut papers,jobs,news,io,0)
                assert ui.WindowHost.now_ns()-before<1_000_000_000
            }
            let desk=std.hot.box_take<Desk>(id)
            assert desk.play(mut at,mut papers,"size","681 497",jobs)
            std.hot.box_put<Desk>(id,move desk)
            let _=round(id,mut papers,jobs,news,io,0)
            let after=std.hot.box_take<Desk>(id)
            let k=after.driver_pane()
            assert after.panes[k].w==681.0 && after.panes[k].h==497.0 && !after.panes[k].dirty
            if links { assert after.panes[k].picker.kind==CHECK_LINKS && after.panes[k].picker.loading }
            if !links && rest.ends_with("Large.md") { assert after.panes[k].part && !after.panes[k].stage.seen.words.is_empty() }
            assert ui.WindowHost.now_ns()-before<1_000_000_000
            if rest.ends_with("Change.md") {
                assert after.panes[k].part && after.panes[k].stage.seen.shots.len()==1
                let folder=folder_of(folder_of(rest))
                assert folder.starts_with("${after.office.guard}/")
                assert (try std.sys.Fs.write_atomic("$folder/astro.config.mjs","")) is .Ok(_)
            }
            assert Mac.gate(1)==1
            std.hot.box_put<Desk>(id,move after)
            settle(id,mut papers,jobs,news,io)
            continue
        }
        if what=="web-idle" {''')
    subprocess.run([root/"bloodw","build","app.main","--release","-o","barrier"],cwd=stage,check=True)
    with tempfile.TemporaryDirectory() as tmp:
        home=Path(tmp).resolve()/"session-proof"
        (home/"dir").mkdir(parents=True)
        (home/"dir/Next.md").write_text("Pier")
        note=home/"Trip.md"
        note.write_text("Coast [next](dir/Next.md)")
        second=home/"Second.md"
        second.write_text("Harbor")
        big=home/"Large.md"
        big.write_text("Coast\n\n"*90000)
        from PIL import Image
        site=home/"site"
        changed=site/"nested/notes/Change.md"
        changed.parent.mkdir(parents=True)
        (site/"nested/public").mkdir()
        (site/"public").mkdir()
        (site/"astro.config.mjs").touch()
        Image.new("RGB",(120,84),"green").save(site/"public/Pier.png")
        changed.write_text("![Pier](/Pier.png)\n\n"+"Coast\n\n"*90000)
        for n,(kind,actions) in enumerate([(0,["at Coast"]),(1,[f"open {note}","hold links","link-state complete"]),
                    (2,[f"open {note}","hold links","link-state complete"]),
                    (3,[f"hold {note}","at Coast"]),(4,[f"open {note}","at Coast",f"hold-second {second}","at Harbor"]),(3,[f"hold {big}","at Coast"]),
                    (3,[f"hold {changed}","at Coast","no-image"])]):
            profile=home/f"profile{n}"
            profile.mkdir()
            (profile/"config").write_text("autosave=false\nreading-font-family=Georgia\nreading-font-size=23\n")
            steps=home/"steps"
            steps.write_text("\n".join(actions))
            p=subprocess.run([stage/"barrier","--headless-drive",steps,*([note] if kind==0 else [])],capture_output=True,text=True,timeout=10,
                env=dict(os.environ,HOME=str(home),SIMPLEMD_BLOOD_HOME=str(home/f"profile{n}"),
                         SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_DRAW="cpu",SIMPLEMD_TEST_BARRIER=str(kind)))
            assert p.returncode==0,(kind,p.stderr[-600:])
            print("UI redrew with worker held",kind,n,flush=True)
