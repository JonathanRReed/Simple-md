#!/usr/bin/env python3
"""Validate the parity inventory against the Electron checkout."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[2]
document = (root / "blood/FEATURES.md").read_text()
files = {p.relative_to(root).as_posix() for p in (root / "app/test").rglob("*") if p.is_file()}
ids, covered, references = set(), set(), set()
errors = []
section = ""
for number, line in enumerate(document.splitlines(), 1):
    if line.startswith("## "):
        section = line[3:]
    for path in re.findall(r"`((?:app/|docs/|blood/)[^`]+|(?:README|ROADMAP)\.md)`", line):
        if not (root / path).is_file():
            errors.append(f"{number}: missing path {path}")
    if not line.startswith("| "):
        continue
    cells = [cell.strip() for cell in line.strip("|").split("|")]
    key = cells[0]
    if re.fullmatch(r"[A-Z][A-Z0-9]*-\d+", key):
        if key in ids:
            errors.append(f"{number}: duplicate ID {key}")
        ids.add(key)
        if len(cells) != 5 or cells[-1] not in {"not started", "works", "partly", "Blood can't yet"}:
            errors.append(f"{number}: malformed feature {key}")
    elif section == "Test coverage" and key not in {"Old test file", "---"}:
        path = key.strip("`")
        if path in covered or path not in files or len(cells) != 2:
            errors.append(f"{number}: invalid coverage row {path}")
            continue
        covered.add(path)
        references.update(part.strip() for part in cells[1].split(","))
errors.extend(f"uncovered: {p}" for p in sorted(files - covered))
errors.extend(f"unknown ID: {i}" for i in sorted(references - ids))
if errors:
    sys.exit("\n".join(errors))
print(f"{len(ids)} checks, {len(covered)} test files, all cited paths present")
