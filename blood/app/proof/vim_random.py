"""Use the transactions build. Compare Vim and the app on generated text only."""
import json
import os
import random
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

assert os.environ.get("MAC_SLOT_HELD")
root=Path(__file__).resolve().parents[2]
seed=int(sys.argv[1])
rng=random.Random(seed)
words=["fox","red","road","wind","over","猫","naïve","אב","שלום","cat"]
actions=["x","X","2x","rL","2rT","dd","yy","yyp","ddp","diw","daw","yiwp","dw","d2w",
         "d$","d0","de","db","vld","Vjd","x.","dw.","cwQ<Esc>","ciwA<Esc>","iB<Esc>",
         "aB<Esc>","IY<Esc>","AX<Esc>","maw`ax",'"ayyj"ap',"2dd","ccQ<Esc>","ccQ<Esc>j.",
         "dG","Gdgg","ggd2j","2d3w","Gddp","/fox<CR>x","?fox<CR>x","y$","yyP"]
motions=["","w","2l","2w","j","j$","G","e","j0","gg","jw","je","3l","l","0","b"]
cases=[]
for _ in range(int(sys.argv[2])):
    doc="\n".join(" ".join(rng.choices(words,k=rng.randrange(3,7))) for _ in range(rng.randrange(3,6)))
    doc="fox "+doc+" fox"
    cases.append((doc,rng.choice(motions),rng.choice(actions)))

def command(keys):
    escaped=keys.replace('"',r'\"').replace("<Esc>",r"\<Esc>").replace("<CR>",r"\<CR>")
    return f'execute "normal! {escaped}"'

def vim(directory):
    out=directory/"output"
    lines=["set nomodeline nofixendofline noswapfile nobackup nowritebackup","let results=[]"]
    for text,motion,action in cases:
        lines+=["enew!",'call setreg("a","")',"""call setreg('"','')""",
                "call setline(1,"+json.dumps(text.split("\n"),ensure_ascii=False)+")","call cursor(1,1)"]
        if motion:lines.append(command(motion))
        # :normal! aborts the remaining keys on an impossible motion.
        # Issue the paste independently as interactive input would.
        if action=='"ayyj"ap':
            lines.append(command('"ayyj'))
            action='"ap'
        if action=="ccQ<Esc>j.":
            lines.append(command("ccQ<Esc>j"))
            action="."
        lines+=[command(action),"""call add(results,json_encode([join(getline(1,'$'),"\\n"),line2byte(line('.'))+col('.')-2,getreg('"'),getreg('a')]))"""]
    lines+=["call writefile(results,'output')","qa!"]
    (directory/"script").write_text("\n".join(lines)+"\n")
    subprocess.run(["/usr/bin/vim","-Nu","NONE","-es","-i","NONE","-n","-S","script"],cwd=directory,timeout=60,check=True)
    return [json.loads(s) for s in out.read_text().splitlines()]

def actual(directory):
    note=directory/"note.md"
    note.write_text("start")
    steps=directory/"steps"
    lines=[f"open {note}","menu 51"]
    for text,motion,action in cases:
        sequence=(motion+action).replace("<Esc>","␛").replace("<CR>","␍")
        lines.append("modal-trial "+text.replace("\n","␊")+"␟"+sequence)
    steps.write_text("\n".join(lines))
    ret=subprocess.run([root/"build/trials","--headless-drive",steps],timeout=90,capture_output=True,
                       env=dict(os.environ,SIMPLEMD_BLOOD_EDIT_ONLY=str(directory),SIMPLEMD_BLOOD_HOME=str(directory/"profile")))
    if ret.returncode:raise RuntimeError(ret.stderr[-600:])
    results=[]
    for line in ret.stderr.decode().splitlines():
        if line.startswith("result "):
            value,head,reg,named=line[7:].replace("␊","\n").split("␟")
            results.append([value,int(head),reg,named])
    return results

with tempfile.TemporaryDirectory(dir=root/"build") as tmp:
    d=Path(tmp)/"session-proof"
    d.mkdir()
    expected=vim(d)
    got=actual(d)
    assert len(got)==len(expected)==len(cases)
    count=Counter()
    for case,old,new in zip(cases,expected,got):
        if old==new:continue
        fields="".join(x for x,a,b in zip("TCRN",old,new) if a!=b)
        count[case[2],fields]+=1
        if count[case[2],fields]==1: print("difference",case,old,new,flush=True)
    print(seed,len(cases),sum(count.values()),count)
    assert not count
