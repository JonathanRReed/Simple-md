"""One single start of the copy: what does it open, and what does it change?"""
from lib import *
e,p=old_env('one'); r=Run([OLD,'--user-data-dir='+p+'/data','--use-mock-keychain',D+'/files/small.md'],e,old_ready,20)
r.hit.wait(15); time.sleep(4)
fs=set()
for pid in tree(r.p.pid):
    for l in subprocess.run(['lsof','-nP','-p',str(pid)],capture_output=True,text=True).stdout.splitlines()[1:]:
        f=l.split(None,8)
        if len(f)>8 and (os.path.expanduser('~') in f[8] or '/Applications/' in f[8] or '->' in f[8]): fs.add(f[3].strip('0123456789')+' '+f[8])
print('ready ms',r.t,'MB',round(r.mb(),1),'processes',len(tree(r.p.pid)))
r.close(); print('\n'.join(sorted(x for x in fs if D not in x)) or 'no file outside'); print('inside',len([x for x in fs if D in x]))
print('\n'.join(l[:200] for _,l in r.lines[:12]))
