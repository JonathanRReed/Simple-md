"""Check the grouping against the original unmapped rows, including count totals."""
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[3]
doc = (root/"blood/FEATURES.md").read_text()
# Per-ID proofs change the current state, but membership in the original
# inventory still follows the baseline coverage map.
old = subprocess.check_output([sys.executable, root/"blood/tools/coverage.py",
                               "--baseline-ids"], text=True).splitlines()
assert len(old) == len(set(old)) == 1510
section = doc.split("## Groups for the 1,510",1)[1].split("\n## ",1)[0]
groups = Counter()
counts = Counter()
covered = []
for line in section.splitlines():
    if not line.startswith("| "):
        continue
    cells = [cell.strip() for cell in line.strip("|").split("|")]
    if len(cells) != 5 or not cells[2].isdigit():
        continue
    name, checks, total, state, evidence = cells
    prefix, numbers = checks.split(" ",1)
    ids = []
    for part in numbers.split(", "):
        bounds = list(map(int,part.split("-")))
        assert 1 <= len(bounds) <= 2 and bounds[0] <= bounds[-1], name
        ids.extend(f"{prefix}-{n:02}" for n in range(bounds[0],bounds[-1]+1))
    assert len(ids) == int(total), name
    assert state in ("works","partly","missing","not wanted"), name
    if state in ("works","partly"):
        paths = re.findall(r"`(blood/[^`]+)`",evidence)
        assert paths and all((root/path).is_file() for path in paths), name
    if state == "not wanted":
        assert evidence, name
    covered.extend(ids)
    groups[state] += 1
    counts[state] += len(ids)
assert Counter(old) == Counter(covered), (Counter(old)-Counter(covered),Counter(covered)-Counter(old))
for state in groups:
    assert f"| {state} | {groups[state]} | {counts[state]} |" in section, state
print(sum(groups.values()),"groups cover",len(old),"checks once each")
