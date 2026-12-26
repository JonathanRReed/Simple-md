"""Work and held are split by file. Do not execute code embedded in documents."""
from sources import Path,order,root,subprocess,sys
import re,json
kinds='flowchart sequence class state er gantt pie git mindmap timeline quadrant xy journey block'.split()
def bench(k,n=12):
    lines={
    'flowchart':['flowchart TD']+[f'N{i} --> N{i+1}' for i in range(n-1)],
    'class':['classDiagram']+[f'C{i} --> C{i+1} : uses' for i in range(n-1)],
    'er':['erDiagram']+[f'E{i} ||--o{{ E{i+1} : owns' for i in range(n-1)],
    'sequence':['sequenceDiagram']+[f'A->>B: message {i}' for i in range(n)],
    'state':['stateDiagram-v2']+[f'S{i} --> S{i+1}' for i in range(n-1)],
    'git':['gitGraph']+[f'commit id: "v{i}"' for i in range(n)],
    'timeline':['timeline']+[f'{2000+i} : Release {i}' for i in range(n)],
    'block':['block-beta','columns 3']+[f'C{i}["Cell {i}"]' for i in range(n)],
    'journey':['journey','section Home']+[f'Task {i}: {i%5+1}: Me' for i in range(n)],
    'pie':['pie']+[f'"Group {i}" : {i+1}' for i in range(n)],
    'gantt':['gantt','First :id, 2025-01-01, 2d']+[f'Task {i} : 2d' for i in range(n-1)],
    'mindmap':['mindmap','  Root']+[f'    Topic {i}' for i in range(n-1)],
    'quadrant':['quadrantChart']+[f'P{i}: [{(i+1)/14}, {((i*5)%12+1)/14}]' for i in range(n)],
    'xy':['xychart-beta','bar '+str(list(range(n))),'line '+str(list(range(n,0,-1)))]}
    return '\n'.join(lines[k])
def examples():
    for k in kinds:
        if k!='flowchart': Path('.run/bench-'+k+'.mmd').write_text(bench(k))
    for n in (10,50,500): Path(f'.run/bench-flowchart-{n}.mmd').write_text(bench('flowchart',n))
def extract(p,s):
    if p.endswith('.mmd'): return [s]
    if p.startswith('packages/examples/'): return re.findall(r'code:\s*`((?:\\.|[^`])*)`',s,re.S)
    if p.endswith(('.ts','.js','.tsx','.json')): s=s.replace(r'\n','\n').replace(r'\`','`')
    out=re.findall(r'(?im)^(?:\s*|.*?["\x27`])(?:```|~~~)mermaid(?:-example)?[ \t]*\r?\n([\s\S]*?)^\s*(?:```|~~~)',s)
    if p.endswith(('.ts','.js','.tsx','.json')):
        out+= [m[2] for m in re.finditer(r'(["\x27`])((?:graph (?:LR|TD|TB|BT|RL)|flowchart|sequenceDiagram|classDiagram|erDiagram|stateDiagram(?:-v2)?|gantt|pie|gitGraph|mindmap|timeline|quadrantChart|xychart(?:-beta)?)\b(?:(?!\1).){1,8192}?)\1',s,re.S) if '\n' in m[2] or '--' in m[2]]
    return out
def corpus(group):
    cases={}
    def add(p,s,kind=''):
        for j,src in enumerate(extract(p,s)):
            path=f'.run/{group}-{len(cases)}.mmd'
            Path(path).write_text(src)
            cases[path]=[p,j,kind]
    for i,line in enumerate(Path('sources.txt').read_text().splitlines()):
        split,p=line.split()
        if split==group:
            family=p.split("/")[2] if p.startswith("e2e/") else ""
            kind=dict(zip("flowchart sequence class-diagram state-diagram-v2 er-diagram gantt pie git mindmap timeline quadrant-chart xychart".split(),kinds)).get(family)
            add(p,Path(".run",str(i)).read_text(),kind or kinds[i//18])
    if group in ("held","real","fresh","trial","round"):
        from external import fetch
        fetch(group,cases)
    paths=subprocess.check_output(['git','-C',str(root),'ls-files','app/test','app/docs','docs','*.md'],text=True).splitlines()
    files=sorted([x for x in paths if not x.startswith('blood/') and x.endswith(('.md','.mmd','.js','.ts','.tsx','.mdx','.markdown','.json','.txt'))],key=order)
    for i,p in enumerate(files):
        if group=='work': add(p,(root/p).read_text(errors='replace'))
    if group=="work":
        samples = {
            '811': 'block-beta\ncolumns 2\nblock:inputs:1\n  columns 1\n  A["User"]\n  B["Editor"]\nend\nblock:outputs:1\n  columns 1\n  C["Draft"]\n  D["Review"]\n  E["Publish"]\nend\n',
            '812': 'block-beta\ncolumns 2\nA["Home"]\nB["Notes"]\nC["Work"]\nD["Plans"]\n',
            '813': 'block-beta\ncolumns 3\nA["First"]\nB["A long label"]\nC["Last"]\n',
            '801': 'journey\nsection Start\nOpen: 3: Sam\nEdit: 5: Sam, Lin\nsection Finish\nSend: 4: Lin\n',
            '802': 'journey\ntitle Getting there\nWalk: 3\nWait: 1\nRide: 5\n',
        }
        for line in Path("gallery.txt").read_text().splitlines():
            for i in line.split()[1:]:
                data = samples[i].encode() if i in samples else Path(f".run/work-{i}.mmd").read_bytes()
                Path(f".run/sheet-{i}.mmd").write_bytes(data)
    Path('.run/'+group+'.json').write_text(json.dumps(cases))
    print(group,len(cases))
if __name__=='__main__':
    examples()
    for g in sys.argv[1:]: corpus(g)
