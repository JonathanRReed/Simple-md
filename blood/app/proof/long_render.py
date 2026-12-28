"""Check complete generated output, including the last block, under a deadline."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time
import re
from html.parser import HTMLParser

class Visible(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
    def handle_data(self,text):
        self.parts.append(text)

assert os.getenv("MAC_SLOT_HELD")
print("load",os.getloadavg(),flush=True)
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()
    env=dict(os.environ,HOME=str(home),SIMPLEMD_BLOOD_HOME=str(home/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(home))
    def render(key,source,limit):
        note=home/(key+".mdx")
        out=home/(key+".html")
        note.write_text(source)
        start=time.monotonic()
        p=subprocess.run([sys.argv[1],"--headless-render",note,out,"--html"],env=env,capture_output=True,timeout=limit)
        elapsed=time.monotonic()-start
        assert elapsed<limit and not p.returncode,(key,p.stderr[-500:])
        assert note.read_text()==source
        parser=Visible()
        parser.feed(out.read_text())
        parser.close()
        print(key,round(elapsed,3),"seconds",flush=True)
        return "".join(parser.parts),elapsed
    code="const ferry = 10; "*30000
    text,_=render("tokens","```js\n"+code+"\n```\n\nEnd.",15)
    assert text.count("ferry")==30000 and "End." in text
    raw="".join(f"Station{i:05} {{row{i:05}}}\n\n" for i in range(20000))
    text,_=render("expression",raw,30)
    assert re.findall(r"Station\d+",text)==[f"Station{i:05}" for i in range(20000)],(len(text),text[-250:])
    assert re.findall(r"row\d+",text)==[f"row{i:05}" for i in range(20000)],text[:300]
    times=[]
    for n in (1000,4000):
        raw="".join(f"<Panel>Wharf{i:04}</Panel>\n\n" for i in range(n))
        text,t=render(f"siblings{n}",raw,12)
        assert re.findall(r"Wharf\d+",text)==[f"Wharf{i:04}" for i in range(n)],text[-200:]
        times.append(t)
    assert times[1]<max(.4,times[0]*8),times
