"""Run from blood after night.py prepare. The two apps alternate first place."""
from pathlib import Path
import os,re,subprocess,statistics,collections
assert os.environ['MAC_SLOT_HELD']
b=Path('build').resolve()
env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(b/'home'),SIMPLEMD_BLOOD_EDIT_ONLY=str(b))
apps=[b/'before',b/'SimpleMD Blood.app/Contents/MacOS/simplemd-blood']
for name in ('flow-0','sequence-2','packet-2'):
    cases=collections.defaultdict(list)
    code=Path(f'pkg/diagram/.run/sheet-{name}.mmd').read_text()
    note=b/'bench.md'
    note.write_text('```mermaid\n'+code+'```\n')
    for n in range(18):
        for app in (apps if n%2==0 else apps[::-1]):
            res=subprocess.run([app,'--headless-render',note,b/'bench.png','--width','760','--height','900'],capture_output=True,check=True,timeout=15,env=env)
            cases[app.name].append(int(re.search(rb'draw (\d+) us',res.stderr)[1]))
    for k,v in cases.items():
        print(name,k,statistics.median(v),min(v),max(v),'us')
