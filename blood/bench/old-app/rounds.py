"""rounds.py KIND PAIRS: old and new app in turn. Results are appended to results.jsonl."""
from lib import *
import random
kind,n=sys.argv[1],int(sys.argv[2]); F=D+'/files/'
FILES={'start':['small.md'],'five':['5mb.md'],'twenty':['20mb.md'],'ten':[f'n{i}.md' for i in range(10)]}[kind]
def old():
    p=D+'/tmp/warm-'+kind; first=not os.path.isdir(p)
    if first: e,_=old_env('warm-'+kind)
    else:
        e={k:v for k,v in os.environ.items() if not k.startswith(('ELECTRON','SMD_'))}; e.update(SMD_USER_DATA=p+'/data',XDG_CONFIG_HOME=p+'/config',TMPDIR=p+'/t/',SMD_PERF='1')
    r=Run([OLD,'--user-data-dir='+p+'/data','--use-mock-keychain']+[F+x for x in FILES],e,old_ready,40)
    r.hit.wait(35); time.sleep(6 if kind=='ten' else 4); m=r.mb(); k=len(tree(r.p.pid)); r.close(); return r.t,m,k,first
def new():
    h=f'{D}/tmp/new-{kind}'; os.makedirs(h,exist_ok=True); s=h+'/steps'
    open(s,'w').write(('ten ' if kind=='ten' else 'cold ')+F+FILES[0])
    r=Run([D+'/ours','--window-drive',s],dict(os.environ,SIMPLEMD_BLOOD_HOME=h+'/home'),lambda l:l.startswith('mark 6 '),25)
    r.p.wait(); time.sleep(.2)
    if r.input: r.close()
    rest=[float(l.split()[2+1]) for _,l in r.lines if l.startswith('mark 12 ')]
    return r.t,(rest or [0])[0],1,False
out=open(D+'/results.jsonl','a')
if not os.path.isdir(D+'/tmp/warm-'+kind): print('first start, not counted',old(),flush=True)
for i in range(n):
    for name in random.sample(['old','new'],2):
        t,m,k,_=(old if name=='old' else new)(); row=dict(kind=kind,app=name,ms=t,mb=m,processes=k,load=round(os.getloadavg()[0],1)); out.write(json.dumps(row)+'\n'); out.flush(); print(row,flush=True)
