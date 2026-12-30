"""How much work one ordinary edit is, for notes of three sizes. Run from blood under mac-slot, macOS only.

  python3 app/proof/typing_work.py            build the counting app and print the table
  python3 app/proof/typing_work.py EXE        the table of an app built before
  python3 app/proof/typing_work.py EXE check  fail when an edit of every day grows with the note
  python3 app/proof/typing_work.py EXE Edit Return "link reference"   only these modes and edits

Counts processor instructions of the app's own thread (thousands), which hardly depend on what else the Mac
does: first from the key to its picture, then what follows until the app is still. Last the blocks laid out.
"""
from pathlib import Path
import concurrent.futures
import hashlib
import os
import statistics
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
root=Path.cwd()
app=root/"app"
cache=Path(os.getenv("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror=cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
MODES={"Edit":59,"Source":51,"Split":84}
SIZES=(25_000,250_000,1_000_000)
MDX=-1
KINDS={0:"no link references",1000:"1,000 link references",MDX:"MDX with tags"}


def build():
    patches={}
    def patch(name,old,new):
        path=mirror/"app"/name
        text=path.read_bytes().decode()
        patches.setdefault(path,text)
        assert text.count(old)==1,old
        path.write_text(text.replace(old,new))
    subprocess.run([app/"alone","check","app"],check=True)
    try:
        patch("native.blood","    fn login_launch()",'''    fn receipt(kind:u32,path:[u8],size:u64,work:u64) = "sm_receipt"
    fn login_launch()''')
        patch("native/app.m","#include <fcntl.h>",r'''#include <fcntl.h>
extern int thread_selfcounts(int kind,void *to,size_t size);
void sm_receipt(uint32_t kind,const uint8_t *path,size_t n,uint64_t size,uint64_t work) {
    uint64_t count[2]={0};
    if (thread_selfcounts(1,count,sizeof count)) abort();
    fprintf(stderr,"count %u %llu %llu %llu %.*s\n",kind,count[0],size,work,(int)n,path);
}''')
        # The step, the round that draws its frame, and everything until the app is still, each on its own.
        patch("drive.blood","        let ok = d.play(mut at, mut papers, what, rest, jobs)\n        std.hot.box_put<Desk>(id, move d)\n",'''        d.receipt(1,line)
        let ok = d.play(mut at, mut papers, what, rest, jobs)
        d.receipt(2,line)
        std.hot.box_put<Desk>(id, move d)
        let _=round(id,mut papers,jobs,news,io,0)
        d=std.hot.box_take<Desk>(id)
        d.receipt(3,line)
        std.hot.box_put<Desk>(id,move d)
''')
        patch("drive.blood","/// Rounds until nothing has come for a while",'''fn Desk.receipt(d:Desk,kind:u32,line:str) needs { Mac } {
    if d.panes.is_empty() { return }
    let p:view Pane=d.panes[d.driver_pane()]
    Mac.receipt(kind,line,p.page.len,p.page.made)
}

/// Rounds until nothing has come for a while''')
        patch("drive.blood",'        if what=="reader-idle" || what=="notice-idle" {',
              '        if what=="reader-idle" { let d=std.hot.box_take<Desk>(id); d.receipt(4,line); std.hot.box_put<Desk>(id,move d) }\n        if what=="reader-idle" || what=="notice-idle" {')
        subprocess.run([root/"bloodw","build","app.main","--release","-o","typing-work"],cwd=mirror,check=True)
    finally:
        for path,text in patches.items():
            path.write_text(text)
    return mirror/"typing-work"


PIECE='''## Harbor {0}

The ferry leaves pier {0} with **bold** words, `code` and [a link](https://example.test/{0}). Plain words follow here.

A second paragraph {0} has only words in it, long enough to wrap onto one more line of the page when it is shown.{1}

- first item {0}
- second item {0}
- third item {0}

| Place | Time |
| --- | --- |
| North {0} | 10 |
| South {0} | 11 |

'''


def note(size,refs):
    """Refs is how many link references the note defines, all used, at most as many as half the note can hold."""
    links=0 if refs==MDX else refs
    end="".join(f"[r{i}]: /to/{i}\n" for i in range(links))
    parts,used,i=[],0,0
    pieces=max((size-len(end))//(len(PIECE)+30),4)
    each=-(-links//pieces)
    while sum(map(len,parts[-1:]))+used<size-len(end):
        some="".join(f" [r{k%links}]" for k in range(i*each,(i+1)*each)) if links else ""
        parts.append(PIECE.format(i,some))
        used+=len(parts[-1])
        i+=1
        if used+len(parts[-1])>=size-len(end): break
    text="".join(parts)+end
    # A tag before every tenth piece, as pages of documentation have them.
    if refs==MDX: text="".join(("<Callout>\n\nMind the gap {0}.\n\n</Callout>\n\n".format(i) if i%10==0 else "")+x for i,x in enumerate(parts))
    return text


class Script:
    """Steps for the app, on a copy of its text, so every place is found again after each edit."""
    def __init__(self,text,mode):
        self.text,self.mode,self.at=text,mode,0
        self.steps=[f"menu {mode}","reader-idle"]
        self.names=[]
    def put(self,at):
        self.at=at
        self.steps.append(f"writing-select {at} {at}")
    def add(self,name,step,text):
        """`text` is None where the app may add more by itself: a list marker, a closing fence."""
        self.steps+=[step,"reader-idle"]
        self.names.append((name,step))
        if text is not None:
            self.text=self.text[:self.at]+text+self.text[self.at:]
            self.at+=len(text)
    def rest(self):
        self.steps.append("reader-idle")
    def undo(self,n=1):
        self.steps+=["menu 10"]*n


def script(text,mode,case):
    s=Script(text,mode)
    k=text.count("## Harbor")//2
    middle=text.index(f"## Harbor {k}\n")
    def after(words): return text.index(words,middle)+len(words)
    para=after(f"has only")
    s.put(para)
    s.rest()
    if case=="letter":
        for _ in range(3): s.add(case,"type x","x")
    elif case=="delete":
        for _ in range(3): s.add(case,"key 127 0",None)
    elif case=="Return":
        s.put(after("Plain words follow here.")); s.rest()
        s.add(case,"key 13 0",None); s.add("letter after Return","type x",None)
    elif case=="list item":
        s.put(after(f"- second item {k}")); s.rest()
        s.add(case,"key 13 0",None); s.add("letter in it","type x",None)
    elif case=="#":
        s.put(text.index("A second",middle)); s.rest()
        s.add(case,"type #",None)
        s.put(after("Plain words follow here.")); s.rest()
        s.steps+=["key 13 0","key 13 0"]
        # A step of the driver can't end in a space.
        s.add("a heading, 3 keys","type # x",None)
    elif case=="fence":
        s.put(after("Plain words follow here.")); s.rest()
        s.steps+=["key 13 0","key 13 0"]
        s.add("fence: 1st and 2nd `","type ``",None)
        s.add("fence: opening","type `",None)
        s.add("fence: letter in it","type x",None)
        s.steps+=["key 13 0"]
        s.add("fence: closing","type ```",None)
    elif case=="table":
        s.put(after(f"| North {k} ")-1); s.rest()
        s.add("table: letter","type x","x")
        s.put(after(f"| South {k} | 11 |")+1); s.rest()
        s.add("table: Return after it","key 13 0",None)
        s.add("table: new row","type | x | y |",None)
    elif case=="link reference":
        s.put(after("Plain words follow here.")); s.rest()
        s.steps+=["key 13 0","key 13 0"]
        s.add("reference: up to ]","type [new]",None)
        s.add("reference: : and /","type :/",None)
        s.add("reference: letter in it","type x",None)
    elif case=="paragraph":
        for i in range(4):
            to=text.index("The ferry",middle)+5 if i%2==0 else para
            s.add("other paragraph",f"writing-select {to} {to}",None)
    return s


CASES=("letter","delete","Return","list item","#","fence","table","link reference","paragraph")


def run(exe,size,refs,name,case):
    with tempfile.TemporaryDirectory() as tmp:
        home=Path(tmp).resolve()/"session-proof"
        home.mkdir()
        (home/"profile").mkdir()
        (home/"profile/config").write_text("autosave=false\nui-motion=off\nspellcheck=false\n")
        file=home/("note.mdx" if refs==MDX else "note.md")
        text=note(size,refs)
        file.write_text(text)
        s=script(text,MODES[name],case)
        steps=s.steps+["reader-idle"]
        (home/"steps").write_text("\n".join(steps)+"\n")
        env=dict(os.environ,HOME=str(home),SIMPLEMD_BLOOD_HOME=str(home/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_DRAW="cpu")
        p=subprocess.run([exe,"--headless-drive",home/"steps",file],env=env,capture_output=True,text=True,timeout=120)
        assert not p.returncode,(size,name,case,p.stderr[-600:])
        assert file.read_text()==text
    rows=[]
    for line in p.stderr.splitlines():
        if line.startswith("count "):
            _,kind,n,_,made,what=line.split(" ",5)
            rows.append((int(kind),what.strip(),int(n),int(made)))
    out={}
    names=list(s.names)
    for i,(kind,what,n,made) in enumerate(rows):
        if kind!=1 or not names or what!=names[0][1]: continue
        label=names.pop(0)[0]
        assert [r[0] for r in rows[i:i+4]]==[1,2,3,4],rows[i:i+5]
        out.setdefault(label,[]).append(((rows[i+2][2]-n)//1000,(rows[i+3][2]-rows[i+2][2])//1000,rows[i+3][3]-made))
    assert not names,(names,[r[1] for r in rows])
    return {k:tuple(int(statistics.median(x)) for x in zip(*v)) for k,v in out.items()}


def table(exe):
    results,labels={},{}
    picked=[k for k in KINDS.values() if k in sys.argv]
    modes=[m for m in MODES if m in sys.argv] or list(MODES)
    cases=[c for c in CASES if c in sys.argv] or CASES
    jobs=[(refs,mode,case,size) for refs in KINDS if not picked or KINDS[refs] in picked for mode in modes for case in cases for size in SIZES]
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for job,got in zip(jobs,pool.map(lambda j: run(exe,j[3],j[0],j[1],j[2]),jobs)):
            refs,mode,case,size=job
            labels[job[:3]]=set(got)
            for label,row in got.items(): results.setdefault((refs,mode,label),{})[size]=row
        # An edit is measured once a run, so what else happens in that moment counts too. Look again at
        # those that seem to grow, and keep the lowest.
        for _ in range(2):
            again=[j for j in jobs if any(k[:2]==j[:2] and more(k[2],row)>GROWS and k[2] in labels[j[:3]] for k,row in results.items())]
            for job,got in zip(again,pool.map(lambda j: run(exe,j[3],j[0],j[1],j[2]),again)):
                refs,mode,case,size=job
                for label,row in got.items():
                    if row<results[refs,mode,label][size]: results[refs,mode,label][size]=row
    return results


def more(label,row):
    return (row[SIZES[2]][0]-row[SIZES[0]][0])//KEYS.get(label,1)


# More than this many thousand instructions a key at the largest size than at the smallest is growth: about 0.3 ms.
GROWS=4_000
KEYS={"a heading, 3 keys":3,"fence: 1st and 2nd `":2,"fence: closing":3,"table: new row":9,"reference: up to ]":5,"reference: : and /":2}
# A fence hides or shows the rest of the note, and MDX is read again as a whole when more than words change.
KNOWN=("fence: opening","fence: closing","fence: letter in it")
def main():
    given=[a for a in sys.argv[1:] if a!="check" and a not in MODES and a not in CASES and a not in KINDS.values()]
    exe=Path(given[0]).resolve() if given else build()
    results=table(exe)
    bad=[]
    last=None
    for (refs,mode,label),row in results.items():
        if last!=(refs,mode):
            print(f"\n{mode}, {KINDS[refs]}: until the picture / after it, blocks laid out",flush=True)
            last=(refs,mode)
        cells=[f"{row[s][0]:>8} /{row[s][1]:>7} {row[s][2]:>3}" for s in SIZES]
        grown=more(label,row)
        print(f"{label:<24}"+" |".join(cells)+f"   {'grows' if grown>GROWS else ''}",flush=True)
        if grown>GROWS: bad.append((KINDS[refs],mode,label,grown))
    print("\ngrow with the note:",len(bad))
    bad=[b for b in bad if b[0]!=KINDS[MDX] and b[2] not in KNOWN]
    if "check" in sys.argv: assert not bad,bad


if __name__=="__main__":
    main()
