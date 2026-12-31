"""Exercise single omissions in the fixed instrumented workspace, never in the checkout."""
import hashlib
import os
from pathlib import Path
import subprocess
from instrument import candidate

assert os.environ.get("MAC_SLOT_HELD")
root=Path(__file__).resolve().parents[2]
app=root/"app"
cache=Path(os.environ.get("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror=cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
subprocess.run([app/"alone","check","app"],check=True)


def cases():
    # name, omitted condition, input, driver commands, expected result
    yield "navigation", "if (key==9 || key==13)", "a|b\n-|-\nx|y", ["key 9 0","key 13 0","type Q"], "a|b\n-|-\nx|Qy"
    yield "row", "if tag == FORMAT_TABLE || (tag>=ROW_ABOVE && tag<=ALIGN_NONE)", "a|b\n-|-\nx|y", ["menu 131"], "a|b\n-|-\n|  |  |\nx|y"
    yield "mixed", "if tag!=INLINE_CODE && mixed_style(s.tree(),s.text(),a,b,tag) is .Some(plan)", "**a** and **b**", ["menu 13","menu 62"], "**a** **and** **b**"
    yield "toggle", "if p.editor.toggle==tag && tag!=0 && p.editor.styled==sel", "# One\n## Two", ["menu 13","menu 148","menu 148"], "# One\n## Two"
    yield "cursors", "if tag==ADD_NEXT || tag==ADD_ALL || tag==COLUMN_BELOW", "x x", ["key 63235 2","menu 164","type Z"], "Z Z"
    yield "restore", "p.editor.others=std.mem.take(mut s.cursors)", "x x", ["key 63235 2","menu 164","type Z","menu 54","type Q"], "Q Q"
    yield "renumber", "if head==sel.anchor && head==span.to", "1. first\n2. next", ["key 63275 0","key 13 0"], "1. first\n2. \n3. next"
    yield "address", "if tag!=PLAIN_PASTE && a<b && paste_address(value) is .Some(url) && paste_prose(s.tree(),a,b)", "hi", ["menu 13","private-paste https://a.b/)","menu 12"], "[hi](<https://a.b/)>)"
    yield "plain", "tag!=PLAIN_PASTE && a<b", "hi", ["menu 13","private-paste https://a.b","menu 162"], "https://a.b"
    yield "table-paste", "let inserted=separate_table(s.text(),a,b,converted)", "aabb", ["key 63235 0","key 63235 0","private-paste A␉B␊x␉y","menu 72"], "aa\n\n| A | B |\n| --- | --- |\n| x | y |\n\nbb"
    yield "complete", "if tag==COMPLETE_LINK", "# Head\n\n[go](#he", ["key 63233 1","menu 166"], "# Head\n\n[go](#head)"
    yield "divider", "if p.editor.split && p.divider_event(s,mut o,ev,x,y)", "test", ["menu 84","drag-divider 32","divider 32"], "test"
    yield "vim", "if p.editor.vim.enabled && p.vim_event(mut s,ev,now)", "one two", ["menu 167","type dw"], "two"
    yield "fold", "if tag == FOLD || tag == UNFOLD", "```\na\n```", ["menu 95","folded 1"], "```\na\n```"
    yield "markdown", "if tag>=STRIKE && tag<=DUPLICATE_LINE || tag==HEADING || tag==TASK ||", "word", ["menu 13","menu 144"], "~~word~~"
    yield "task", "if tag>=STRIKE && tag<=DUPLICATE_LINE || tag==HEADING || tag==TASK ||", "- [ ] foo", ["menu 67"], "- [x] foo"


with candidate(mirror) as stage:
    def patch(file,old,new):
        path=stage/"app"/file
        text=path.read_text()
        assert old in text,old
        path.write_text(text.replace(old,new,1))
    patch("editor.blood","struct Editor {",'struct Editor {\n    omit: str = ""')
    patch("drive.blood",'        "carets" => {','        "omit" => d.panes[k].editor.omit=rest.clone()\n        "carets" => {')
    for name,old,*_ in cases():
        if name=="task": continue
        if name=="markdown":
            new='if p.editor.omit!="markdown" && p.editor.omit!="task" && (tag>=STRIKE && tag<=DUPLICATE_LINE || tag==HEADING || tag==TASK) ||'
        elif name=="plain":
            new='(tag!=PLAIN_PASTE || p.editor.omit=="plain") && a<b'
        elif name=="table-paste":
            new='let inserted=if p.editor.omit=="table-paste" { converted.clone() } else { separate_table(s.text(),a,b,converted) }'
        elif old.startswith('if '):
            condition=old[3:]
            if ' || ' in condition and ' is ' not in condition:
                condition='('+condition+')'
            new=f'if p.editor.omit!="{name}" && '+condition
        else:
            new=f'if p.editor.omit!="{name}" {{ '+old+' }'
        patch("typing.blood",old,new)
    exe=stage/"probe"
    subprocess.run([root/"bloodw","build","app.main","--release","-o","probe"],cwd=stage,check=True)
    import sys
    sys.argv=[sys.argv[0],str(exe)]
    from vim_reference import run,check
    for name,_,raw,steps,want in cases():
        status,out=run(raw,[*steps,check(want)])
        assert status==0,(name,out)
        status,out=run(raw,["omit "+name,*steps,check(want)])
        print(name,"caught" if status==1 and "FAILED" in out else "survived",flush=True)
