#!/usr/bin/env python3
"""Validate the parity inventory against the Electron checkout."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[2]
document = (root / "blood/FEATURES.md").read_text()
files = {p.relative_to(root).as_posix() for p in (root / "app/test").rglob("*") if p.is_file()}
ids, covered, references = set(), set(), set()
core, internals, indexed = set(), set(), set()
old_state = "not applicable: old internals"
states = {"not started", "works", "partly", "Blood can't yet", old_state}
errors = []
section = ""
for number, line in enumerate(document.splitlines(), 1):
    if line.startswith("## "):
        section = line[3:]
    if section == "Core list":
        for key in re.findall(r"\b[A-Z][A-Z0-9]*-\d+\b", line):
            if key in core:
                errors.append(f"{number}: duplicate core ID {key}")
            core.add(key)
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
        if len(cells) != 5 or cells[-1] not in states:
            errors.append(f"{number}: malformed feature {key}")
        elif cells[-1] == old_state:
            internals.add(key)
            if not cells[3].startswith("Keep ") or not cells[3][5:].strip():
                errors.append(f"{number}: missing user promise for {key}")
    elif section == "Source index" and key not in {"Old entry", "---"}:
        if len(cells) != 2:
            errors.append(f"{number}: malformed source index entry {key}")
        indexed.update(re.findall(r"`([^`]+)`", key))
        references.update(part.strip() for part in cells[-1].split(","))
    elif section == "Test coverage" and key not in {"Old test file", "---"}:
        path = key.strip("`")
        if path in covered or path not in files or len(cells) != 2:
            errors.append(f"{number}: invalid coverage row {path}")
            continue
        covered.add(path)
        references.update(part.strip() for part in cells[1].split(","))
errors.extend(f"uncovered: {p}" for p in sorted(files - covered))
src = root / "app/src"
commands = set(re.findall(r'\{id: "([^"]+)", label:', (src / "shared/commands.ts").read_text()))
channels = {name for path in src.glob("*preload.ts")
            for name in re.findall(r'"(smd:[\w:-]+)"', path.read_text())}
errors.extend(f"missing source index entry: {name}" for name in sorted((commands | channels) - indexed))
errors.extend(f"unknown source index entry: {name}" for name in sorted(indexed - commands - channels))
if not 60 <= len(core) <= 100:
    errors.append(f"expected 60 to 100 core checks, found {len(core)}")
errors.extend(f"old internals in core list: {i}" for i in sorted(core & internals))
errors.extend(f"unknown ID: {i}" for i in sorted((references | core) - ids))
if errors:
    sys.exit("\n".join(errors))
print(f"{len(ids)} checks, {len(core)} core, {len(internals)} old internals, {len(covered)} test files, all cited paths present")
