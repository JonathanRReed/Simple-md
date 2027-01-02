import ctypes,json,os,shutil,signal,subprocess,sys,threading,time
D=os.path.dirname(os.path.abspath(__file__)); libc=ctypes.CDLL(None)
OLD=D+'/copy/SimpleMD.app/Contents/MacOS/Electron'
def quiet():
    r=subprocess.run([D+'/quiet'],capture_output=True,text=True)
    if r.returncode: print('STOP, not quiet:',r.stdout.strip(),flush=True)
    return r.returncode==0
def foot(pid):
    b=(ctypes.c_uint64*64)()
    return b[2+7] if libc.proc_pid_rusage(pid,4,b)==0 else 0   # ri_phys_footprint
def tree(pid):
    kids={}
    for l in subprocess.run(['ps','-Ao','pid=,ppid='],capture_output=True,text=True).stdout.splitlines():
        a,b=map(int,l.split()); kids.setdefault(b,[]).append(a)
    out=[pid]
    for p in out: out+=kids.get(p,[])
    return out
def old_env(name,drive=None):
    prof=f'{D}/tmp/{name}'; shutil.rmtree(prof,ignore_errors=True); os.makedirs(prof+'/config'); os.makedirs(prof+'/data'); os.makedirs(prof+'/t')
    open(prof+'/data/settings.json','w').write(json.dumps({'autosave':False,'launchAtLogin':False,'recents':[]}))
    e={k:v for k,v in os.environ.items() if not k.startswith(('ELECTRON','SMD_'))}
    e.update(SMD_USER_DATA=prof+'/data',XDG_CONFIG_HOME=prof+'/config',TMPDIR=prof+'/t/',SMD_PERF='1')
    if drive: e['SMD_DRIVE']=drive
    return e,prof
class Run:
    """Starts a program only when quiet; ends it when someone comes back."""
    def __init__(s,cmd,env,seen,limit=30):
        if not quiet(): sys.exit(3)
        s.lines=[]; s.hit=threading.Event(); s.t=None; s.input=False
        s.t0=time.time(); s.p=subprocess.Popen(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',cwd=D,start_new_session=True)
        s.seen=seen; s.end=s.t0+limit
        threading.Thread(target=s.read,daemon=True).start(); threading.Thread(target=s.watch,daemon=True).start()
    def read(s):
        for l in s.p.stdout:
            now=time.time(); s.lines.append((now-s.t0,l.rstrip()))
            if s.t is None and s.seen(l): s.t=(now-s.t0)*1000; s.hit.set()
    def watch(s):
        while s.p.poll() is None:
            if time.time()>s.end: s.stop(); return
            if subprocess.run([D+'/quiet'],stdout=subprocess.DEVNULL).returncode: s.input=True; s.stop(); return
            time.sleep(.7)
    def stop(s):
        try: os.killpg(s.p.pid,signal.SIGTERM)
        except ProcessLookupError: return
        except PermissionError:  # already ended by itself
            s.p.wait(4); return
        try: s.p.wait(4)
        except subprocess.TimeoutExpired: os.killpg(s.p.pid,signal.SIGKILL); s.p.wait()
    def mb(s): return sum(map(foot,tree(s.p.pid)))/1048576
    def close(s):
        s.stop()
        if s.input: print('STOP, someone is back',flush=True); sys.exit(3)
def old_ready(l): return '"marker":"first-readable"' in l
