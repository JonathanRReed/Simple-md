"""Check the supplemental evidence independently of the historical inventory."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[3]
doc = (root/"blood/FEATURES.md").read_text()
table = doc.split("## Save, review lock and file watching by ID\n",1)[1].split("\n## ",1)[0]
rows = re.findall(r"^\| `([A-Z]+-\d+)` \| (Proven|Open) \| ([^|]+) \|$",table,re.M)
expected = []
for prefix, count in (("SAVE",40),("LOCK",17),("WATCH",100)):
    ids = [f"{prefix}-{i:02}" for i in range(1,count+1)]
    expected.extend(ids)
    done = sum(result=="Proven" for key,result,_ in rows if key in ids)
    assert f"{prefix} has {done} proven and {count-done} open." in table,prefix
assert [key for key,_,_ in rows]==expected
for key,result,note in rows:
    assert f"| {key} |" in doc,key
    if result=="Proven":
        files=re.findall(r"`(blood/[^\x60]+)`",note)
        assert files and all((root/f).is_file() for f in files),key
    else:
        assert note.strip(),key
print(len(rows),"checks with individual evidence or gaps")
