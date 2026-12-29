"""Read complete literal rows, a local data file and a code snippet as inert text."""
from pathlib import Path
from html.parser import HTMLParser
import json
import os
import subprocess
import sys
import tempfile


class Result(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows=[]
        self.code=[]
        self.text=""
        self.pre=False
        self.hidden=False
    def handle_starttag(self,tag,attrs):
        assert tag not in ("script","iframe","object")
        if tag=="details": self.hidden=True
        if tag=="tr": self.rows.append([])
        if tag in ("th","td"): self.rows[-1].append("")
        if tag=="pre":
            self.code.append("")
            self.pre=True
        if tag in ("th","td"): self.cell=True   # inline code inside a cell belongs to it
    def handle_endtag(self,tag):
        if tag=="pre": self.pre=False
        if tag=="details": self.hidden=False
        if tag in ("th","td"): self.cell=False
    def handle_data(self,data):
        if self.hidden: return
        if self.pre: self.code[-1]+=data
        if getattr(self,"cell",False): self.rows[-1][-1]+=data
        self.text+=data


assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp).resolve()
    root=base/"docs"
    root.mkdir()
    source=root/"catalog.mdx"
    raw="""import widgets from './widgets.json'

# Controls

<ComponentCatalog items={widgets} />

<PropsTable props={[{name:'count', type:'number', default:0, description:'Rows per page'}, {name:'label', type:'string', required:true, description:'Name <script>'}]} />

<CodeSnippet src="./demo.tsx" />

<Include path="note.md" />
"""
    code="export const demo = () => <b>Example & text</b>\n"
    (root/"widgets.json").write_text(json.dumps([{"name":"Menu","description":"Pick a file"},
                                                {"name":"Switch","description":"Select a mode"}]))
    (root/"demo.tsx").write_text(code)
    (root/"note.md").write_text("**Nested note**")
    (base/"outside.tsx").write_text("UNRELATED")
    (root/"alias.tsx").symlink_to(base/"outside.tsx")
    def render(text,name):
        source.write_text(text)
        out=base/(name+".html")
        subprocess.run([sys.argv[1],"--headless-render",source,out,"--html"],
            env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(base/"profile")),timeout=15,check=True)
        assert source.read_text()==text
        parsed=Result()
        parsed.feed(out.read_text())
        return parsed
    if "CATALOG_PICTURES" in os.environ:
        source.write_text(raw)
        for theme in ("light","dark"):
            dest=Path(os.environ["CATALOG_PICTURES"])/f"{theme}.png"
            subprocess.run([sys.argv[1],"--headless-render",source,dest,"--theme",theme,"--width","780","--height","980"],
                env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(base/"profile")),timeout=15,check=True)
    result=render(raw,"valid")
    assert result.rows==[["Name","Description"],["Menu","Pick a file"],["Switch","Select a mode"],
        ["Name","Type","Required","Default","Description"],["count","number","","0","Rows per page"],
        ["label","string","true","","Name <script>"]],result.rows
    assert code.strip() in [s.strip() for s in result.code] and "Nested note" in result.text,result.text[-600:]
    invalid=render("""<PropsTable props={[{name:'partial'},load()]} />

<CodeSnippet src="../outside.tsx" />

<CodeSnippet src="alias.tsx" />

<CodeSnippet src={compute()} />
""","invalid")
    assert not invalid.rows and not invalid.code and "UNRELATED" not in invalid.text
    print("Static catalog, literal API fields, local includes and rejected dynamic values passed")
