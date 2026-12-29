"""Pass URL arguments to the actual app. No scheme registration or external handler."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import quote

assert os.environ["MAC_SLOT_HELD"]
exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    steps=root/"steps"
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu")
    notes=[root/name for name in ("First.md","Test %20.md","Test  .md","NoExtension","Last.txt","Image.png")]
    for note in notes: note.write_text(note.name)
    body="# Start\n\n"+"Paragraph\n\n"*100+"# Destination\n\n"+"End\n\n"*50
    notes[0].write_text(body)

    def check(*args,steps_text="say",code=0):
        steps.write_text(steps_text)
        run=subprocess.run([exe,"--headless-drive",steps,*args],cwd=root,env=env,input=b"",capture_output=True,timeout=8)
        assert run.returncode==code,(str(args)[:120],run.returncode,run.stderr[-400:])
        if code: assert run.stderr and not run.stdout
        return run.stderr

    check(notes[0],notes[1].as_uri(),notes[2].as_uri()+"?ignored",notes[2].as_uri()+"#ignored",
          "file://other"+str(notes[2]),notes[3].as_uri(),notes[5].as_uri(),notes[4].as_uri(),
          steps_text="menu 194\nchoices First.md|Test %20.md|NoExtension|Last.txt")
    check(notes[1].as_uri(),steps_text="source-bytes Test␠%20.md")
    check(notes[3].as_uri().replace("file:///","file://localhost/"),steps_text="source-bytes NoExtension")
    base="simplemd://open?path="
    path=quote(str(notes[0]),safe="")
    url=base+path
    check(url,steps_text="at Start")
    check(url+"&heading=destination",steps_text="at Destination")
    check("simplemd://open/?path="+path+"&line=203",steps_text="at Destination")
    for ext in ("mdx","markdown","mdown","mkd"):
        note=root/("Page."+ext)
        note.write_text("Page")
        check(base+str(note),steps_text="source-bytes Page")
    for value in ["0","01","-1","+2","%202","4294967296","1.5","1%00"]:
        check(url+"&line="+value,code=2)
    for suffix in ["&line=2&heading=start","&heading=","&line=1&line=2","&path="+path,"&export=pdf",
                   "&heading=a%0Ab","&heading=%00","&heading="+"🌙"*2049,"#bad"]:
        check(url+suffix,code=2)
    for prefix in ["simplemd://other","simplemd://open:80","simplemd://name@open","simplemd://open/file"]:
        check(prefix+"?path="+path,code=2)
    for value in ["relative.md",str(notes[4]),str(notes[5]),"%FF.md","%00.md"]:
        check(base+value,code=2)
    missing=root/"missing.md"
    check(base+str(missing),code=1)
    assert not missing.exists()
    check(url+"&heading="+"🌙"*2048,code=1)
    check(str(notes[0])+"#"+"é"*2048,code=1)
    check(str(notes[0])+"#"+"é"*2049,code=2)
    check("--follow",notes[0],steps_text="tail-on\nat End")
    check("--follow",notes[0],notes[1],code=2)
    check("--follow","--wait",notes[0],code=2)
    assert notes[0].read_text()==body
    print("Mixed paths, URL limits, both locations and disk follow passed")
