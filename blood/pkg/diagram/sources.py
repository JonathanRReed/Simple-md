"""Freeze the split by pathname before fetching or reading any source."""
import hashlib, pathlib, json, subprocess, sys
from pathlib import Path
rev='ef22d26f0e006097633e95145c004f625708b6da'
base='https://raw.githubusercontent.com/mermaid-js/mermaid/'+rev+'/'
root=Path('../../..')
def order(p): return hashlib.sha256(p.encode()).digest()
def freeze():
    paths=[x['path'] for x in json.load(open('.run/tree'))['tree']]
    manifest=[]
    for kind,doc,example in zip('flowchart sequence class-diagram state-diagram-v2 er-diagram gantt pie git mindmap timeline quadrant-chart xychart'.split(),'flowchart sequenceDiagram classDiagram stateDiagram entityRelationshipDiagram gantt pie gitgraph mindmap timeline quadrantChart xyChart'.split(),'flowchart sequence class state er gantt pie git mindmap timeline quadrant-chart xychart'.split()):
        files=sorted([p for p in paths if p.startswith('e2e/diagrams/'+kind+'/') and p.endswith('.mmd')],key=order)[:16]
        files+=['packages/docs/syntax/'+doc+'.md','packages/examples/src/examples/'+example+'.ts']
        for i,p in enumerate(sorted(files,key=order)):
            manifest.append(('held' if i%3==0 else 'work')+' '+p)
    Path('sources.txt').write_text('\n'.join(manifest)+'\n')
def fetch(group):
    for i,line in enumerate(Path('sources.txt').read_text().splitlines()):
        split,p=line.split()
        if split!=group: continue
        dest=Path('.run',str(i))
        if not dest.exists():
            subprocess.run(['curl','-fsSL','--retry','2','--max-time','20',base+p,'-o',dest],check=True)
if __name__=='__main__':
    Path('.run').mkdir(exist_ok=True)
    if sys.argv[1]=='freeze': freeze()
    else: fetch(sys.argv[1])
