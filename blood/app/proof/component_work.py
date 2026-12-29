"""Count visits to MDX ranges and frames in a disposable copy of the mapper."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
from instrument import candidate

assert os.environ["MAC_SLOT_HELD"]
root = Path(__file__).resolve().parents[2]
app = root/"app"
cache = Path(os.getenv("SIMPLEMD_BLOOD_ROOT", Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror = cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
subprocess.run([app/"alone","check","app"],check=True)
with candidate(mirror) as stage:
    page = stage/"pkg/page"
    path = page/"mdx.blood"
    text = path.read_text()
    text = text.replace("struct Components {","struct Components {\n    visits:u64=0",1)
    # Instrument each iteration, including the walks back up the parent stack.
    start = text.index("fn components(tree:")
    end = text.index("    out.cuts.sort()",start)
    body,loops = re.subn(r"(?m)^( +(?:for|while) [^{\n]+\{)",r"\1 out.visits+=1;",text[start:end])
    assert loops>=7
    text = text[:start]+body+text[end:]
    text = text.replace("priv fn caption(mut c: Caption,", "priv fn caption(mut work:u64,mut c: Caption,",1)
    text = text.replace("    for mark in r.syntax {","    for mark in r.syntax { work+=1",1)
    text = text.replace("        let color = caption(mut label,r,source,out.pictures,out.values)",
                        """        let visits=0u64
        let color=caption(mut visits,mut label,r,source,out.pictures,out.values)
        out.visits+=visits""",1)
    path.write_text(text)
    literals=page/"literals.blood"
    text=literals.read_text()
    assert text.count("    for r in ranges {")==1
    literals.write_text(text.replace("    for r in ranges {","    for r in ranges { c.visits+=1"))
    (page/"component_walk_tests.blood").write_text(r'''namespace page
test "count sibling mapping visits" {
    provide { std.sys.Host } {
        let previous=0u64
        for n in [250u64,500,1000] {
            let raw=""
            let offsets:Vec<u64>=[]
            for i in 0..n {
                offsets.push(raw.len())
                raw.push("<Card title='t$i'>\n\nBody $i {value$i}\n\n</Card>\n\n")
            }
            let doc=text.Document.open(std.bytes.of_str(raw),text.Options {})?
            defer doc.close()
            let tree=markdown.parse(raw,markdown.Options.for_path("cards.mdx"))
            defer tree.close()
            let result=components(tree,doc.text())
            assert result.problem=="" && result.frames.len()==n
            for i in 0..n {
                let f=result.frames[i]
                assert f.start==offsets[i] && f.parent==0 && f.card
                assert raw[f.body..f.end].trim()=="Body $i {value$i}"
            }
            std.sys.Stdio.eprintln("cards $n visits ${result.visits}")
            assert result.visits>=n && result.visits<20000
            if previous>0 { assert result.visits*10<previous*23 }
            previous=result.visits
        }
    }
}
''')
    subprocess.run([root/"bloodw","test","--show-output","-k","page.count sibling mapping visits"],cwd=stage,check=True)
