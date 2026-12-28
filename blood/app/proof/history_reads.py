"""Run in mac-slot after app/build-app. Count complete reads during tab switches.
The disposable copy shares the counter between the document and its snapshots.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from instrument import candidate

assert os.environ["MAC_SLOT_HELD"]
root=Path(__file__).resolve().parents[2]
cache=Path(os.environ.get("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror=cache/hashlib.sha1(str(root/"app").encode()).hexdigest()[:12]


def instrument(stage):
    def edit(name,old,new):
        p=stage/name
        data=p.read_bytes()
        assert data.count(old.encode())==1,old
        p.write_bytes(data.replace(old.encode(),new.encode()))
    content="pkg/text/content.blood"
    edit(content,"    priv file: FileFacts","    priv file: FileFacts\n    priv tally: std.sync.Shared<std.sync.Mutex<u64>>")
    edit("pkg/text/document.blood","Content { pages: new_pages()", "Content { tally:std.sync.Shared.new_mutex(0u64),pages: new_pages()")
    edit(content,"        pages: Shared.share(c.pages)","        tally:Shared.share(c.tally)\n        pages: Shared.share(c.pages)")
    edit(content,"let Content { pages, chunks, .. } = move c",
        "let Content { pages, chunks, tally, .. } = move c\n    std.sync.Shared.release_mutex(move tally)")
    start="pub fn Content.read(c: Content, from: u64, to: u64, f: |[u8]| -> ()) {"
    edit(content,start,"""pub fn Content.traversals(c: Content) -> u64 {
    std.sync.Shared.with_mutex(c.tally) { mut count => count }
}

"""+start+"""
    if from==0 && to>=c.len() { std.sync.Shared.with_mutex(c.tally) { mut count => count+=1 } }""")
    edit("app/drive.blood",'        "source-bytes" => {','''        "traversals" => {
            let i=paper_of(papers,d.panes[k].id) ?? { return false }
            let c=papers[i].content()
            if rest=="force" { let _=c.bytes(0,c.len()) }
            std.sys.Stdio.eprintln("traversals ${c.traversals()} length ${c.len()}")
        }
        "source-bytes" => {''')


def exercise(exe):
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp).resolve()
        peer=base/"Other.md"
        peer.write_text("Pier")
        note=base/"Test.md"
        raw="\ufeffstart\r\n"+"this is a line.\n"*10000+"Last\r"
        note.write_bytes(raw.encode())
        profile=base/"home"
        profile.mkdir()
        (profile/"config").write_text("autosave=false\n")
        steps=base/"steps"
        actions=[f"open {note}","menu 51","writing-select 0 0","type x","carets 1,1","traversals",
            f"open {peer}","menu 188","carets 1,1","traversals","traversals force","menu 54","carets 0,0","menu 55","carets 1,1"]
        steps.write_text("\n".join(actions))
        run=subprocess.run([exe,"--headless-drive",steps],capture_output=True,text=True,timeout=22,
            env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(base)))
        assert not run.returncode,run.stderr[-500:]
        totals=[(int(s.split()[1]),int(s.split()[3])) for s in run.stderr.splitlines() if s.startswith("traversals ")]
        print(totals)
        before,after,forced=totals
        assert before==after and forced==(after[0]+1,after[1]) and after[1]==len(raw.encode())-2
        assert note.read_bytes()==raw.encode()


with candidate(mirror) as stage:
    instrument(stage)
    exe=stage/"copy-check"
    subprocess.run([root/"bloodw","build","app.main","--release","-o",exe],cwd=stage,check=True)
    exercise(exe)
    subprocess.run([sys.executable,"-B",root/"app/proof/daily_history.py",exe],check=True,timeout=75)
