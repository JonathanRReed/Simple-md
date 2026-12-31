"""Check the grouping against the original unmapped rows, including count totals."""
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[3]
doc = (root/"blood/FEATURES.md").read_text()


def expand(checks):
    prefix, numbers = checks.split(" ",1)
    ids = []
    for part in numbers.split(", "):
        bounds = list(map(int,part.split("-")))
        assert 1 <= len(bounds) <= 2 and bounds[0] <= bounds[-1], checks
        ids.extend(f"{prefix}-{n:02}" for n in range(bounds[0],bounds[-1]+1))
    return ids


# The coverage map now includes later proofs. Freeze the original output of
# tools/coverage.py --baseline-ids at df6da0ba so a new proof never drops an ID.
baseline = Path(__file__).with_name("grouped-ids.txt").read_text().splitlines()
old = [key for row in baseline for key in expand(row)]
assert len(old) == len(set(old)) == 1510
unmapped = subprocess.check_output([sys.executable, root/"blood/tools/coverage.py",
                                    "--baseline-ids"], text=True).splitlines()
assert set(unmapped) <= set(old), set(unmapped)-set(old)
current = dict(re.findall(r"^\| ([A-Z0-9]+-\d+) \|.*?\| ([^|]+) \|$", doc, re.M))
assert set(old) <= current.keys(), set(old)-current.keys()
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
    ids = expand(checks)
    assert len(ids) == int(total), name
    assert state in ("works","partly","missing","not wanted"), name
    if state in ("works","partly"):
        paths = re.findall(r"`(blood/[^`]+)`",evidence)
        assert paths and all((root/path).is_file() for path in paths), name
    if state == "works":
        for key in ids:
            assert current[key] == "works" or (
                current[key] == "does not apply" and "Different on purpose:" in evidence
            ), (name, key, current[key])
    if state == "not wanted":
        assert evidence, name
    covered.extend(ids)
    groups[state] += 1
    counts[state] += len(ids)
assert Counter(old) == Counter(covered), (Counter(old)-Counter(covered),Counter(covered)-Counter(old))
for state in groups:
    assert f"| {state} | {groups[state]} | {counts[state]} |" in section, state
print(sum(groups.values()),"groups cover",len(old),"checks once each")
