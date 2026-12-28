"""Compare frozen local probes without creating, fetching or running a rival."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import os
import re
from statistics import median
import subprocess

import geometry
from replay import root, digest, run

assert os.environ['MAC_SLOT_HELD']
before, after = run/'before', run/'native'
bench = sorted(run.glob('bench-[0-9]*.mmd'))
assert len(bench)==3
times = defaultdict(list)
for i in range(24):
    for app in ([before,after] if i%2==0 else [after,before]):
        for row in subprocess.check_output([app,*bench],text=True).splitlines():
            path, ns, *_ = row.split()
            times[app.name,Path(path).stem].append(int(ns))
for key, values in sorted(times.items()):
    print(*key,median(values),'ns, median of 24 warm medians')

# replay.py prepare writes to the shared cache. Use its existing split
# read-only, checking both manifest hashes and each source instead.
version = (root/'version.txt').read_text().splitlines()
assert digest(Path('third.tsv').read_bytes()) == version[1].split()[0]
assert digest((root/'split.tsv').read_bytes()) == version[2].split()[0]
cases = {}
for line in (root/'split.tsv').read_text().splitlines():
    name, path, sha = line.split('\t')
    raw = (root/path).read_bytes()
    assert digest(raw)==sha
    cases[name] = raw
assert len(cases)==150

# The 90 original choices were a different set. The work manifest
# identifies exact files. External repository examples require byte hashes.
work = [row.split('\t') for row in Path('work.tsv').read_text().splitlines()]
known = {digest(raw):raw for raw in cases.values()}
for file in root.rglob('*.mmd'):
    data=file.read_bytes()
    known[digest(data)] = data
missing=Counter()
for i,line in enumerate(Path('third.key').read_text().splitlines()):
    family, name, _ = line.split()
    group, idx = Path(name).stem.split('-')
    raw = None
    if group=='work':
        path, n, *_ = work[int(idx)]
        if path.endswith('.mmd') and n=='0' and (root/path).is_file():
            raw=(root/path).read_bytes()
    else:
        manifest = Path('repositories.tsv' if group=='real' else group+'.tsv')
        rows=[x.split('\t') for x in manifest.read_text().splitlines() if x.startswith(group+'\t')]
        raw=known.get(rows[int(idx)][-1])
    if raw is None:
        missing[group]+=1
    else:
        cases[f'pairs-{family}-{i}']=raw
print('Original pair sources missing',dict(missing),flush=True)

base=run/'night-replay'
base.mkdir()
stats=defaultdict(Counter)
comparison={}
for app in (before,after):
    dest=base/app.name
    dest.mkdir()
    files=[]
    for name,raw in cases.items():
        f=dest/f'sheet-{name}.mmd'
        f.write_bytes(raw)
        files.append(f)
    subprocess.run([app,*files],check=True,timeout=45)
    for name,f in zip(cases,files):
        scene=json.loads(Path(str(f)+'.new').read_text())
        part=name.split('-')[0]
        counts=stats[part,app.name]
        counts['total']+=1
        if scene['error']:
            print(name,app.name,scene['error'])
        else:
            counts['drawn']+=1
            faults=geometry.native(scene)
            counts['clean']+=not any(faults.values())
            if faults:
                print(name,app.name,dict(faults))
        words=Counter(re.findall(r'\w+',' '.join(scene['labels'])))
        ink=digest(Path(str(f)+'.light.svg').read_bytes())
        if app==before:
            comparison[name]=(words,ink)
        else:
            prior, old=comparison[name]
            if words!=prior:
                print(name,'word changes',sum((prior-words).values()),sum((words-prior).values()))
            if ink!=old:
                counts['changed']+=1
                print('changed',name)
for key,counts in sorted(stats.items()):
    print(*key,dict(counts))
