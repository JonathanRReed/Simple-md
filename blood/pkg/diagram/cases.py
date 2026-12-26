"""Work and held are split by file. Do not execute code embedded in documents."""
from sources import Path,order,root,subprocess,sys
import re,json
kinds='flowchart sequence class state er gantt pie git mindmap timeline quadrant xy'.split()
samples=[
'flowchart LR\nA[Draft] --> B{Ready?}\nB -->|yes| C[Publish]\nB -->|no| D[Revise]',
'sequenceDiagram\nparticipant A as Alice\nparticipant B as Bob\nA->>B: Ready?\nB-->>A: Yes\nNote over A,B: Ship it',
'classDiagram\nDocument <|-- Note\nDocument : +String title\nNote : +save()\nNote --> Folder : stored in',
'stateDiagram-v2\n[*] --> Draft\nDraft --> Ready : approve\nReady --> Sent\nSent --> [*]',
'erDiagram\nAUTHOR ||--o{ BOOK : writes\nAUTHOR { string name }\nBOOK { string title }',
'gantt\ntitle Release\nsection Build\nDesign :a, 2026-01-01, 4d\nImplement :b, after a, 5d\nsection Verify\nTest :after b, 3d',
'pie showData\ntitle Time\n"Writing" : 50\n"Reading" : 30\n"Review" : 20',
'gitGraph\ncommit id: "init"\nbranch dev\ncommit id: "edit"\ncheckout main\ncommit id: "fix"\nmerge dev id: "ship"',
'mindmap\n  root((Editor))\n    Write\n      Markdown\n      Tables\n    Read\n      Diagrams',
'timeline\ntitle Editions\nsection Alpha\n2024 : Editor : Tables\nsection Beta\n2025 : Diagrams\n2026 : Export',
'quadrantChart\ntitle Projects\nx-axis Small --> Large\ny-axis Low --> High\nquadrant-1 Plan\nquadrant-2 Do\nquadrant-3 Later\nquadrant-4 Review\nA: [0.3, 0.7]\nB: [0.8, 0.4]',
'xychart-beta\ntitle "Reads"\nx-axis [Jan, Feb, Mar, Apr, May]\ny-axis "Visits" 0 --> 100\nbar [20,30,55,50,80]\nline [15,25,35,55,70]']
def bench(k,n=12):
    lines={
    'flowchart':['flowchart TD']+[f'N{i} --> N{i+1}' for i in range(n-1)],
    'class':['classDiagram']+[f'C{i} --> C{i+1} : uses' for i in range(n-1)],
    'er':['erDiagram']+[f'E{i} ||--o{{ E{i+1} : owns' for i in range(n-1)],
    'sequence':['sequenceDiagram']+[f'A->>B: message {i}' for i in range(n)],
    'state':['stateDiagram-v2']+[f'S{i} --> S{i+1}' for i in range(n-1)],
    'git':['gitGraph']+[f'commit id: "v{i}"' for i in range(n)],
    'timeline':['timeline']+[f'{2000+i} : Release {i}' for i in range(n)],
    'pie':['pie']+[f'"Group {i}" : {i+1}' for i in range(n)],
    'gantt':['gantt','First :id, 2025-01-01, 2d']+[f'Task {i} : 2d' for i in range(n-1)],
    'mindmap':['mindmap','  Root']+[f'    Topic {i}' for i in range(n-1)],
    'quadrant':['quadrantChart']+[f'P{i}: [{(i+1)/14}, {((i*5)%12+1)/14}]' for i in range(n)],
    'xy':['xychart-beta','bar '+str(list(range(n))),'line '+str(list(range(n,0,-1)))]}
    return '\n'.join(lines[k])
def examples():
    for k,s in zip(kinds,samples):
        Path('.run/sheet-'+k+'.mmd').write_text(s)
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
        if split==group: add(p,Path('.run',str(i)).read_text(),kinds[i//18 if i<216 else (i-216)//12])
    paths=subprocess.check_output(['git','-C',str(root),'ls-files','app/test','app/docs','docs','*.md'],text=True).splitlines()
    files=sorted([x for x in paths if not x.startswith('blood/') and x.endswith(('.md','.mmd','.js','.ts','.tsx','.mdx','.markdown','.json','.txt'))],key=order)
    for i,p in enumerate(files):
        if group=='work': add(p,(root/p).read_text(errors='replace'))
    Path('.run/'+group+'.json').write_text(json.dumps(cases))
    print(group,len(cases))
if __name__=='__main__':
    examples()
    for g in sys.argv[1:]: corpus(g)
