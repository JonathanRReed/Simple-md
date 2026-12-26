"""real.py BINARY PROJECT: opens copies of 120 real Markdown files, edits, saves, undoes; bytes, tags and rights must match. Written by the lead, so not tuned to."""
import glob,os,random,subprocess,sys,tempfile
from pathlib import Path
B,P=sys.argv[1:3]
fs=[f for r in('old-app/node_modules','blood-src') for f in glob.glob(P+'/'+r+'/**/*.md',recursive=True) if 100<os.path.getsize(f)<400000]
random.Random(99).shuffle(fs)
ok=bad=0
def same(f):
    x=subprocess.run(['xattr','-px','com.example.tag',f],capture_output=True,text=True).stdout.split()
    return x==['68','69'] and (os.stat(f).st_mode&0o777)==0o640
for g in range(20):
    with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as t:
        root=Path(t).resolve()/'session-proof'; root.mkdir(mode=0o700); steps=[]; want={}
        for i,f in enumerate(fs[g*6:g*6+6]):
            b=open(f,'rb').read()
            try: b.decode()
            except: continue
            if b'\0' in b: continue
            if i%3==1: b=b.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
            if i%3==2 and not b.startswith(b'\xef\xbb\xbf'): b=b'\xef\xbb\xbf'+b
            n=root/f'{i} ü #{g}.md'; n.write_bytes(b); os.chmod(n,0o640); subprocess.run(['xattr','-w','com.example.tag','hi',str(n)])
            mode=51 if i%2 else 59
            s=[f'open {n}',f'menu {mode}','type Qé🙂','menu 52','say']
            bom=b.startswith(b'\xef\xbb\xbf'); k=3 if bom else 0
            w=b[:k]+'Qé🙂'.encode()+b[k:]
            if i>=3: s+=['menu 54','menu 52','say']; w=b
            steps+=s; want[n]=w
        steps+=['menu 7','quit?']; sc=root/'steps'; sc.write_text('\n'.join(steps))
        r=subprocess.run([B,'--headless-drive',sc],env=dict(os.environ,SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_HOME=t+'/s'),capture_output=True,text=True,timeout=60)
        extra=[p.name for p in root.iterdir() if p not in want and p.name not in('steps','.drafts')]
        for n,w in want.items():
            if n.read_bytes()==w and same(n): ok+=1
            else:
                bad+=1; h=n.read_bytes(); print('BAD',n.name,len(h),len(w),h[:30],w[:30],same(n),r.stderr[-200:])
        if r.returncode or extra: print('rc',r.returncode,extra,r.stderr[-200:])
print('real files ok',ok,'bad',bad)
