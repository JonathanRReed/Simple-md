"""rounds.py [--try] [--minutes 45] [--out FILE] [NAME...]: our app and the four in turn. Everything goes into one JSON file.
Stopped or interrupted? The same command goes on where it was. --try does only the uncounted first starts.
Exit code 3: someone is at the Mac. NAME limits it to some apps."""
import random,signal,subprocess,sys,time
from statistics import median
from lib import *
args=sys.argv[1:]
def opt(k,d):
    if k not in args: return d
    i=args.index(k); v=args[i+1]; del args[i:i+2]; return v
minutes=float(opt('--minutes',45)); OUT=opt('--out',R+'/results.json'); trial='--try' in args; names=[a for a in args if a!='--try'] or list(APPS)
END=time.time()+minutes*60
# The rare kinds come early, so that a short night still has them.
PLAN=['small']*4+['mdx']+['five']*3+['small']*6
try: D=json.load(open(OUT))
except FileNotFoundError: D={'runs':[],'left_out':{}}
def save():
    open(OUT+'.new','w').write(json.dumps(D,indent=1)); os.replace(OUT+'.new',OUT)
def count(a,kind,mode,first=False): return sum(r['app']==a and r['kind']==kind and r['mode']==mode and r['first']==first for r in D['runs'])
def words(a,kind): return [r['word_ms'] for r in D['runs'] if r['app']==a and r['kind']==kind and 'word_ms' in r]
def run(a,kind,mode,first=False):
    c=[RUN+'/measure','--word',WORD,'--pids',RUN+'/pids','--log',f'{RUN}/{a}/log']
    c+=['--limit','6'] if a.startswith('standin-') else ['--front']      # stand-ins never take the keyboard
    if a in NO_RECENTS: c.append('--no-recents')
    if mode=='memory': c+=['--memory','--after',str(max(words(a,kind) or [10000]))]     # the 8 quiet seconds begin once the note is there
    for k,v in env(a).items(): c+=['--env',f'{k}={v}']
    p=subprocess.Popen(c+['--']+command(a,kind),stdout=subprocess.PIPE,text=True)
    try: o=p.communicate(timeout=130)[0]
    except BaseException: p.send_signal(signal.SIGTERM); p.wait(10); raise
    r=json.loads(o); r.update(app=a,kind=kind,first=first,load=round(os.getloadavg()[0],1)); r.pop('program',None)
    print(a,kind,mode,'first' if first else '',{k:v for k,v in r.items() if k not in('app','kind','mode','first','load')},flush=True)
    if p.returncode: print('STOP:',r['outcome'],r.get('why','')); table(); sys.exit(3)
    if r['outcome']=='no accessibility': sys.exit('STOP: '+r['why'])
    D['runs'].append(r); mine=real_files(r)
    bad=sum(x['app']==a and x['outcome'] in('died','no window') for x in D['runs'])
    if r['outcome']=='dialog': D['left_out'][a]=r['why']
    elif bad>=2: D['left_out'][a]=r['outcome']+' twice'
    save()
    if mine: print('STOP: it opened files of the real app:',*mine,sep='\n'); sys.exit(4)
def table():
    def cell(rows,k,n=0):
        v=[r[k] for r in rows if k in r]; return f'{median(v):.{n}f} ({min(v):.{n}f} to {max(v):.{n}f})' if v else '-'
    print('\n| Note | App | Window, ms | Readable, ms | Memory, MB | CPU in 10 s, ms | Runs | Not readable | Behind another window |\n| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
    for kind in KINDS:
        for a in names:
            if a in D['left_out']: print(f"| {kind} | {a} | left out: {D['left_out'][a].replace('|','/')[:120]} | | | | | | |"); continue
            w,m=([r for r in D['runs'] if r['app']==a and r['kind']==kind and r['mode']==x and not r['first']] for x in('word','memory'))
            print(f"| {kind} | {a} | {cell(w,'window_ms')} | {cell(w,'word_ms')} | {cell(m,'memory_mb')} | {cell(m,'cpu_ms_in_10s')} | {len(w)}+{len(m)} | {sum(r['outcome']=='no word' for r in w)} | {sum(r.get('covered',False) for r in w+m)} |")
signal.signal(signal.SIGTERM,lambda *_:sys.exit(143))
for kind in KINDS:
    for a in names:
        if a not in D['left_out'] and not count(a,kind,'word',True): run(a,kind,'word',True)
if not trial:
    for i,kind in enumerate(PLAN):
        want=PLAN[:i+1].count(kind)
        for a in random.sample(names,len(names)):
            for mode in('word','memory'):
                if a in D['left_out'] or count(a,kind,mode)>=want: continue
                if mode=='word' and [r['outcome'] for r in D['runs'] if (r['app'],r['kind'],r['mode'])==(a,kind,'word')][-2:]==['no word']*2: continue
                if time.time()>END-60: print('STOP: time is up, the same command goes on'); table(); sys.exit(0)
                run(a,kind,mode)
table()
