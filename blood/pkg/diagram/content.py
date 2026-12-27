"""One source per row. Required visible words precede the first pipe."""
import json
from pathlib import Path
import re
import subprocess
import sys

import geometry

name, executable = sys.argv[1:]
cases = Path(name+'.txt').read_text().splitlines()
paths = []
for i,row in enumerate(cases,1):
    words,source = row.split('|',1)
    path = Path(f'.run/sheet-{name}-{i:02}.mmd')
    path.write_text(source.replace('\\n','\n')+'\n')
    paths.append(path)
subprocess.run([executable,*paths],check=True)
drawn = words_ok = clean = 0
for i,(row,path) in enumerate(zip(cases,paths),1):
    result = json.loads(Path(str(path)+'.new').read_text())
    if result['error']:
        print(i,result['error'])
        continue
    drawn += 1
    words = set(row.split('|',1)[0].split())
    missing = words - set(re.findall(r'[\w-]+',' '.join(result['labels'])))
    faults = geometry.native(result)
    if missing or faults:
        print(i,missing,faults)
    words_ok += not missing
    clean += not missing and not faults
print(len(paths),'cases',drawn,'drawn',words_ok,'words',clean,'words and geometry')

# The baseline drew several wrong relationships, directives as periods,
# ordinary task rows and default-size points. Check those independently.
if name == 'content':
    failures = []
    for i,path in enumerate(paths,1):
        r = json.loads(Path(str(path)+'.new').read_text())
        if r['error']:
            continue
        if 29 <= i <= 34:
            op = ['||--o{','||--o{','||--o{','||--|{','||--o{','|o--|{'][i-29]
            if r['items'][0]['text'] != op:
                failures.append(i)
        if i == 38 and r['boxes'][-1][1] != r['boxes'][-2][1]:
            failures.append(i)
        if i in (39,40) and any(t.startswith('direction ') for t in r['labels']):
            failures.append(i)
        if i in (56,57) and r['rects'][-1][2] != (20 if i == 56 else 18):
            failures.append(i)
    print('additional structure failures', failures)
