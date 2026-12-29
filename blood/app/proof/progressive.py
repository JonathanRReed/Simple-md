"""Headless release copy. Control delivery of real worker results and count parser calls."""
from pathlib import Path
import os,hashlib,subprocess
from instrument import candidate

assert os.environ["MAC_SLOT_HELD"]
root=Path(__file__).resolve().parents[2]
app=root/"app"
cache=Path(os.getenv("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror=cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
subprocess.run([app/"alone","check","app"],check=True)
with candidate(mirror) as stage:
    def before(name, token, body):
        p=stage/name
        s=p.read_text()
        assert s.count(token)==1,token
        p.write_text(s.replace(token,body+token))

    before("app/drive.blood",'        if what=="first-shot" {',Path(__file__).with_suffix(".in").read_text())
    # Count parser submissions, accepted revisions and the starts of the
    # prose passes at the app boundary. No changes to dependency capabilities.
    before("app/native.blood","    fn wake()", '    fn parser_call() = "sm_parser_call"\n')
    before("app/native/app.m","#include <fcntl.h>",'#include <stdio.h>\nvoid sm_parser_call(void) { fprintf(stderr,"trace parser\\n"); }\n')
    before("app/work.blood","    let tree = markdown.parse_all","    Bell.parser_call()\n")
    before("app/pane.blood","    peer_title: bool", "    edits:u64=0\n    selections:u64=0\n    selected_steps:u64=0\n    body_steps:u64=0\n")
    before("app/typing.blood","    if p.editor.client != 0 && !p.editor.live && !p.editor.split {","    p.edits+=1\n")
    before("app/frame.blood","        p.selected_count=page.Summary.selection","        p.selections+=1\n")
    before("app/frame.blood","    p.selected_count.step(paper.syntax(),paper.content())","    p.selected_steps+=1\n")
    before("app/input.blood","            p.summary.step(paper.syntax(), paper.content())","            p.body_steps+=1\n")
    with (stage/"app/drive.blood").open("a") as f:
        f.write("""
fn deliver(queue:std.sync.Channel<News>,move message:News) {
    match queue.try_send(move message) {
        .Ok(_) => {}
        .Err(back) => match move back { .Full { item } => item.close(), .Closed { item } => item.close() }
    }
}
""")
    subprocess.run([root/"bloodw","build","app.main","--release","-o","probe"],cwd=stage,check=True)
    base=stage/"session-proof"
    base.mkdir()
    def run(name,actions):
        steps=base/"steps"
        steps.write_text("\n".join(actions))
        proc=subprocess.run([stage/"probe","--headless-drive",steps],env=dict(os.environ,
            HOME=str(base),SIMPLEMD_BLOOD_HOME=str(base/name),SIMPLEMD_BLOOD_EDIT_ONLY=str(base),
            SIMPLEMD_BLOOD_DRAW="cpu"),cwd=stage,timeout=30,text=True,capture_output=True)
        print(name,proc.stderr[-1700:],flush=True)
        assert proc.returncode==0
        return proc.stderr
    (base/"Long.md").write_text("# First\n\n```js\nconst pier = 42\n```\n\n"+
        "".join(f"Dock {i} "+("North ferry. "*80)+"\n\n" for i in range(600))+"LastWharf\n")
    (base/"New.md").write_text("Harbor")
    run("complete",["prefix","drawn-block const pier = 42","key 63275 0","drawn-block LastWharf"])
    run("replacement",["supersede","source-bytes Harbor","at Harbor","no-block const pier = 42"])
    note=base/"Counts.md"
    body="North pier.\n\n"*2000
    note.write_text(body)
    for mode in (51,59,84):
        log=run(str(mode),[f"open {note}",f"menu {mode}","reader-idle","count-mark caret",
            "writing-select 1 1","writing-select 2 2","writing-select 3 3","reader-idle","count-state empty",
            "count-mark selection","writing-select 0 10","reader-idle","count-state 2",
            "count-mark edit","writing-select 0 0","type X","reader-idle","count-state empty","carets 1,1","count-mark end"])
        assert log.count("trace parser")==1
        samples=[tuple(map(int,line.split()[2:])) for line in log.splitlines() if line.startswith("measure ")]
        assert len(samples)==4
        start,caret,selected,edited=samples
        assert caret==start
        assert selected==(start[0],start[1]+1,start[2]+1,start[3])
        assert edited==(start[0]+1,selected[1],selected[2],start[3]+1)
