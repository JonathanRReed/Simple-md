"""After app/alone build, instrument the same private mirror and rebuild under tools/light or mac-slot."""
from pathlib import Path
import hashlib,sys,subprocess
app=Path(__file__).resolve().parents[1]
mirror=Path.home()/'.t3/projects/simple-md-blood/cache/alone'/hashlib.sha1(str(app).encode()).hexdigest()[:12]
def change(name,a,b):
    p=mirror/'app'/name
    raw=(app/name).read_text()
    assert a in raw
    p.write_text(raw.replace(a,b,1))
change('editor.blood','struct Editor {','struct Editor {\n    profile: [u64; 3] = [0; 3]')
def tick(name,a,i):
    p=mirror/'app'/name
    raw=p.read_text()
    assert a in raw
    p.write_text(raw.replace(a,'p.editor.profile['+str(i)+'] = std.perf.now_ns()\n    '+a,1))
tick('editor.blood','let commands = std.mem.take',0)
tick('editor.blood','if layout { p.prepare_source(mut s) }',1)
tick('source.blood','let _ = ui.MacTextHost.notify(p.host, 0)',2)
change('drive.blood','let ok = d.play(mut at, mut papers, what, rest, jobs)\n        std.hot.box_put<Desk>(id, move d)','''let began = std.perf.now_ns()
        let ok = d.play(mut at, mut papers, what, rest, jobs)
        std.hot.box_put<Desk>(id, move d)
        if what=="key" || what=="type" || what=="menu" && rest=="164" {
            let _ = round(id,mut papers,jobs,news,io,0)
            let stop = std.perf.now_ns()
            let frame = std.hot.box_take<Desk>(id)
            let k = frame.driver_pane()
            let t = frame.panes[k].editor.profile
            let count = frame.panes[k].editor.others.len()
            std.sys.Stdio.eprintln("time $line input ${t[0].saturating_sub(began)} commands ${t[1].saturating_sub(t[0])} layout ${t[2].saturating_sub(t[1])} rest ${stop.saturating_sub(t[2])} total ${stop-began} others $count")
            std.hot.box_put<Desk>(id,move frame)
        }''')
extras=[]
if len(sys.argv)>2 and sys.argv[2]=='worker':
    extras=['native/find.inc','native/review.inc']
    change(extras[0],'scanText(scan);','''if (getenv("SIMPLEMD_PROOF_DELAY")) {
                fprintf(stderr,"worker started\\n");
                [NSThread sleepForTimeInterval:0.075];
            }
            scanText(scan);''')
    change(extras[1],'dispatch_async(dispatch_get_main_queue(), ^{','dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 140*NSEC_PER_MSEC), dispatch_get_main_queue(), ^{')
if len(sys.argv)>2 and sys.argv[2]=='mutant':
    extras=['typing.blood']
    change(extras[0],'else if p.page.object_hit(x,y-p.down()) is .Some(obj) { std.num.min(obj,s.text().len()) }','')
try:
    subprocess.run([app.parent/'bloodw','build','app.main','--release','-o',str(mirror/'probe')],cwd=mirror,check=True)
    import shutil
    shutil.copy(mirror/'probe',Path(sys.argv[1]).resolve())
finally:
    for name in ['drive.blood','editor.blood','source.blood']+extras:
        (mirror/'app'/name).write_bytes((app/name).read_bytes())
