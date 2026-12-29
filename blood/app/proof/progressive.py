"""Headless release copy. Control delivery of real worker results and count parser calls."""
from pathlib import Path
import os,sys,hashlib,subprocess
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
    def trace(name,line,what):
        before("app/"+name+".blood",line,'    provide { std.sys.Host } { std.sys.Stdio.eprintln("trace '+what+'") }\n')
    trace("work","    let tree = markdown.parse_all","parallel")
    trace("typing","    if p.editor.client != 0 && !p.editor.live && !p.editor.split {","edit")
    trace("frame","        p.selected_count=page.Summary.selection","selection ${range.0} ${range.1}")
    trace("frame","    p.selected_count.step(paper.syntax(),paper.content())","count selected")
    trace("input","            p.summary.step(paper.syntax(), paper.content())","count body")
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
            "count-mark edit","writing-select 0 0","type X","reader-idle","count-state empty","carets 1,1"])
        init,remaining=log.split("measure caret\n")
        move,remaining=remaining.split("measure selection\n")
        selected,edit=remaining.split("measure edit\n")
        assert init.count("trace parallel")==1
        assert "trace " not in move
        assert selected.count("trace ")==2 and "trace selection 0 10" in selected
        assert edit.count("trace edit")==1 and "trace selection " not in edit
        assert "trace parallel" not in edit and edit.count("trace count body")==1
