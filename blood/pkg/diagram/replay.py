"""Replay the pinned public split offline. No source text leaves the Mac."""
import collections
import hashlib
import json
import sys
from pathlib import Path
from sources import rev

root = Path.home()/'.t3/projects/simple-md-blood/oracle/mermaid'
run = Path('.run')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def prepare(stage):
    manifest = Path('third.tsv').read_bytes()
    groups = collections.defaultdict(list)
    for row in manifest.decode().splitlines():
        kind, path, expected = row.split('\t')
        raw = (root/path).read_bytes()
        if digest(raw) != expected:
            raise ValueError(path)
        groups[kind].append((expected, path))
    split = []
    for i, (kind, cases) in enumerate(sorted(groups.items())):
        for j, (sha, path) in enumerate(sorted(cases)):
            part = 'open' if j < 7+i%2 else 'closed'
            name = f'{part}-{kind}-{j:02}'
            split.append(f'{name}\t{path}\t{sha}\n')
            if stage == part:
                (run/(name+'.mmd')).write_bytes((root/path).read_bytes())
    assert len(split) == 150
    data = ''.join(split).encode()
    (root/'third.tsv').write_bytes(manifest)
    (root/'split.tsv').write_bytes(data)
    (root/'version.txt').write_text(
        f'{rev}\n{digest(manifest)}  third.tsv\n{digest(data)}  split.tsv\n')
    print((root/'version.txt').read_text(), end='')


def score(parts):
    import geometry
    counts = collections.defaultdict(collections.Counter)
    for row in (root/'split.tsv').read_text().splitlines():
        name, _, sha = row.split('\t')
        part, kind, _ = name.split('-')
        if part not in parts:
            continue
        path = run/(name+'.mmd')
        assert digest(path.read_bytes()) == sha
        n = json.loads(Path(str(path)+'.new').read_text())
        pele = json.loads(Path(str(path)+'.old').read_text())
        c = counts[kind]
        c['total'] += 1
        c['pele'] += int('error' not in pele)
        if n['error']:
            print(name, n['error'])
            continue
        c['drawn'] += 1
        faults = geometry.native(n)
        c['clean'] += int(not any(faults.values()))
        c.update(faults)
        if faults:
            print(name, faults)
    for kind, c in sorted(counts.items()):
        print(kind, dict(c))
    print('total', dict(sum(counts.values(), collections.Counter())))


if __name__ == '__main__':
    if sys.argv[1] == 'score':
        score(sys.argv[2:])
    else:
        prepare(sys.argv[1])
