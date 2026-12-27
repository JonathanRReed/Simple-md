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
