"""Compare generated reader fixtures to the old app's installed offline renderers."""
import json
import os
from pathlib import Path
import unicodedata
import subprocess
import tempfile
from lxml import html
from github_writing import article, exe

assert os.environ["MAC_SLOT_HELD"]
old = Path.home()/".t3/projects/simple-md-blood/old-app"
languages = [
    ("javascript","js","const x = 1;"), ("python","py","def f(x): return x + 1"),
    ("yaml","yml","name: test"), ("rust","rs","fn main() {}"),
    ("shellscript","bash","echo hi"), ("diff","patch","+added\n-removed"),
    ("hcl","tf",'resource "a" "b" {}'), ("shellsession","console","$ ls"),
    ("bat","cmd","echo hi"), ("typst","typst","#let x = 1"),
]
formulas = [(r"\frac{x^2}{y}","mfrac"), (r"\sqrt{x+2}","msqrt"), ("x^2","msup"),
            (r"\begin{matrix}1 & 2 \\ 3 & 4\end{matrix}","mtable")]
# Only fixed test strings are given to these packages. No document code runs.
script = r"""
import { createHighlighterCore,createCssVariablesTheme } from "shiki/core";
import { createOnigurumaEngine } from "shiki/engine/oniguruma";
import katex from "katex";
const [langs,math] = JSON.parse(await Bun.stdin.text());
const highlighter = await createHighlighterCore({
    themes:[createCssVariablesTheme({name:"simplemd",variablePrefix:"--smd-"})],
    langs:[],engine:createOnigurumaEngine(import("shiki/wasm"))});
const fences=[];
for(const [name,alias,sample] of langs) {
    await highlighter.loadLanguage(import("@shikijs/langs/"+name));
    fences.push(highlighter.codeToTokensBase(sample,{lang:name,theme:"simplemd",tokenizeTimeLimit:0}));
}
const expressions=[false,true].flatMap(displayMode=>math.map(([src])=>
    katex.renderToString(src,{displayMode,output:"mathml",trust:false,throwOnError:true})));
console.log(JSON.stringify({fences,expressions}));
"""
reference = json.loads(subprocess.check_output(["bun","--no-install","-e",script],cwd=old,
    input=json.dumps([languages,formulas]),text=True,timeout=35))
source = "\n\n".join(f"```{name}\n{sample}\n```" for lang,alias,sample in languages for name in (lang,alias))
native = html.fragment_fromstring(article(source),create_parent=True).xpath(".//pre/code")
assert len(native)==2*len(languages)
for i,(lang,alias,sample) in enumerate(languages):
    expected = reference["fences"][i]
    assert "\n".join("".join(t["content"] for t in line) for line in expected)==sample
    a,b = native[i*2:i*2+2]
    assert a.text_content()==b.text_content()==sample
    def runs(code):
        return [(s.text_content(),s.get("style")) for s in code.xpath(".//span")]
    assert runs(a)==runs(b),alias
    print(alias,"colored spans",len(runs(a)),"Shiki tokens",sum(map(len,expected)))
    assert runs(a), (alias,sample)
expr = "\n\n".join([f"Inline ${s}$." for s,_ in formulas]+[f"$$\n{s}\n$$" for s,_ in formulas])
body = html.fragment_fromstring(article(expr),create_parent=True)
math = body.xpath(".//math")
assert len(math)==len(formulas)*2,html.tostring(body)[:1400]
for i,(ours,ref) in enumerate(zip(math,reference["expressions"])):
    old_math=html.fragment_fromstring(ref,create_parent=True).xpath(".//math")[0]
    s,tag=formulas[i%len(formulas)]
    for m in (old_math,ours):
        assert m.get("display","inline")==("inline" if i<len(formulas) else "block")
        assert m.xpath(".//annotation[@encoding='application/x-tex']/text()")==[s],s
        assert len(m.xpath(".//"+tag))==1,s
    def leaves(m):
        return [unicodedata.normalize("NFKC",t.text_content()) for t in m.xpath(".//mi|.//mn|.//mo")]
    assert leaves(ours)==leaves(old_math),(s,leaves(ours),leaves(old_math))
print("Inline and block math match the KaTeX structures, symbols and source")

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"Reader.md"
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu")
    note.write_text(expr)
    steps = root/"steps"
    steps.write_text(f"open {note}\nsize 840 1400\nmath-painted 4 4\n")
    subprocess.run([exe,"--headless-drive",steps],env=env,check=True,timeout=15)
    for theme in ("light","dark"):
        def render(column):
            note.write_text("\n\n".join(f"```{entry[column] if column<2 else 'unknown'}\n{entry[2]}\n```"
                                          for entry in languages))
            image = root/f"{theme}{column}.png"
            subprocess.run([exe,"--headless-render",note,image,"--height","2200","--theme",theme],
                           env=env,check=True,timeout=15)
            return image.read_bytes()
        assert render(0)==render(1)!=render(2)
print("Reader submitted formula glyphs and drew identical alias pages in both appearances")
