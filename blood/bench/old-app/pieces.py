"""Waits for a quiet Mac, runs one piece after the other, cleans and compares after each. Stops at any change."""
from lib import *
end=time.time()+float(sys.argv[1]); SLOT=[os.path.expanduser('~/.local/bin/mac-slot'),'run','--project','Simple-md-Blood','--gb','3','--limit','280','--']
want=[('start',5,20),('ten',3,3),('five',3,3),('twenty',3,3),('typing',2,2)]
def have(k):
    try: return sum(json.loads(l)['kind']==k and json.loads(l)['app']=='old' for l in open(D+'/results.jsonl'))
    except FileNotFoundError: return 0
fails=0
while time.time()<end:
    todo=[(k,min(n,t-have(k))) for k,n,t in want if have(k)<t]
    if not todo: print('ALL DONE'); break
    if subprocess.run([D+'/quiet'],stdout=subprocess.DEVNULL).returncode: time.sleep(45); continue
    k,n=todo[0]; print('piece',k,n,time.strftime('%H:%M'),flush=True)
    c=subprocess.run(SLOT+[sys.executable,D+('/keys.py' if k=='typing' else '/rounds.py')]+([str(n)] if k=='typing' else [k,str(n)]),cwd=D).returncode
    r=subprocess.run(['sh','clean.sh'],cwd=D,capture_output=True,text=True); print('exit',c,r.stdout[-500:],flush=True)
    if 'SAME' not in r.stdout: print('CHANGED, stopped'); sys.exit(1)
    if c not in (0,3): fails+=1
    if fails>=2: print('two failures, stopped'); sys.exit(1)
print('end',{k:have(k) for k,_,_ in want})
