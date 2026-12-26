"""Select unseen upstream fixtures without consulting either renderer."""
import hashlib
import json
import sys
from pathlib import Path

from sources import base, order

families = 'architecture c4 class er flowchart git mindmap requirement sequence state'.split()
more = 'agentflow block cynefin eventmodeling gantt info ishikawa journey kanban packet pie radar railroad sankey swimlanes timeline tree-view treemap usecase venn wardley xychart quadrant'.split()
folders = {'class':'class-diagram', 'er':'er-diagram', 'state':'state-diagram-v2', 'quadrant':'quadrant-chart'}
root = Path('.run/pub')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def freeze():
    prior = {line.split()[1] for line in Path("sources.txt").read_text().splitlines()}
    used = {line.split()[-1] for name in ['fresh','repositories','trial','round']
            for line in Path(name+'.tsv').read_text().splitlines()}
    seen = {b' '.join(p.read_bytes().split()) for name in ('held','work','real','trial','round')
            for p in Path('.run').glob(name+'-*.mmd')}
    for split, kinds, count in [('third',families,15),('sample',more,8)]:
        manifest = []
        for kind in kinds:
            folder = root/'packages/conformance/src/quadrant' if kind=='quadrant' else root/'e2e/diagrams'/folders.get(kind,kind)
            remaining = count
            for p in sorted(folder.rglob('*.mmd'),key=lambda f:order(str(f.relative_to(root)))):
                if str(p.relative_to(root)) in prior:
                    continue
                raw = p.read_bytes()
                key = b' '.join(raw.split())
                if not key or key in seen or digest(raw) in used:
                    continue
                seen.add(key)
                manifest.append('\t'.join([kind,str(p.relative_to(root)),digest(raw)])+'\n')
                remaining -= 1
                if not remaining:
                    break
            if remaining:
                print(kind,count-remaining)
        if split=='third':
            assert len(manifest)==150
        with open(split+'.tsv','x') as out:
            out.writelines(manifest)


def prepare(split):
    cases = {}
    for row in Path(split+'.tsv').read_text().splitlines():
        kind, name, expected = row.split('\t')
        raw = (root/name).read_bytes()
        if digest(raw)!=expected:
            raise ValueError(name)
        path = f'.run/{split}-{len(cases)}.mmd'
        Path(path).write_bytes(raw)
        cases[path] = [base+name,0,kind]
    Path('.run/'+split+'.json').write_text(json.dumps(cases))


if __name__=='__main__':
    if sys.argv[1]=='freeze':
        freeze()
    else:
        prepare(sys.argv[1])
