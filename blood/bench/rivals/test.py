"""Window tests with stand-ins, only on a disposable GitHub Mac."""
import plistlib,signal,subprocess,sys,time
from lib import *
from prepare import compile_measure

require_runner()
def standin(a,texts):
    C=bundle(a)+'/Contents/'; shutil.rmtree(f'{RUN}/{a}',ignore_errors=True); os.makedirs(C+'MacOS')
    p={'CFBundleIdentifier':f'{ID}-{a}','CFBundleExecutable':'standin','CFBundleName':'Standin','CFBundlePackageType':'APPL','LSUIElement':True}
    if a=='standin-nonetypes': p['CFBundleDocumentTypes']=[{'CFBundleTypeName':'Markdown','CFBundleTypeRole':'Editor','NSDocumentClass':'Note',
        'LSItemContentTypes':['net.daringfireball.markdown'],'LSHandlerRank':'None'}]
    plistlib.dump(p,open(C+'Info.plist','wb')); shutil.copy(RUN+'/standin',C+'MacOS/standin')
    subprocess.run(['codesign','-f','-s','-',bundle(a)],check=True,capture_output=True)
    for k,t in texts.items(): write(note(a,k),t)

S=["standin-"+k for k in STAND]
subprocess.run(['clang','-fobjc-arc','-framework','Cocoa','-framework','WebKit',HERE+'/standin.m','-o',RUN+'/standin'],check=True)
for a in S: standin(a, notes())
compile_measure()
reader = subprocess.check_output([RUN+'/measure','--reader'],text=True).strip()
T=RUN+'/test-idle'
compile_measure(T)
bad=0
def say(name,ok,r):
    global bad; bad+=not ok; r.pop('program',None); print('ok  ' if ok else 'BAD ',name,r,flush=True)
def start(a,*o,tool='measure'):
    c=[RUN+'/'+tool,'--check-files','--word',WORD,'--limit','5','--pids',RUN+'/pids',*o]+(['--no-recents'] if a in NO_RECENTS else [])
    if reader == 'picture' and '--memory' not in o: c.append('--picture')
    if a == 'ours': c += ['--env', 'SIMPLEMD_BLOOD_HOME='+home(a)+'/blood']  # only this test checks recents
    for k,v in env(a).items(): c+=['--env',f'{k}={v}']
    return subprocess.Popen(c+['--']+command(a,'small'),stdout=subprocess.PIPE,text=True)
def recent():
    try: return os.stat(os.path.expanduser('~/Library/Application Support/com.apple.sharedfilelist/com.apple.LSSharedFileList.RecentDocuments.sfl4')).st_mtime_ns
    except FileNotFoundError: return None
before=recent()
def done(p): r=json.loads(p.communicate(timeout=60)[0]); return r,p.returncode
def alive(): return subprocess.run(['pgrep','-f',RUN+'/standin-'],capture_output=True,text=True).stdout.split()
# One after the other: these are times.
for k,want in(('text','ok'),('web','ok'),('never','no word'),('dialog','dialog'),('licence','dialog'),('notypes','no window'),('nonetypes','ok')):
    r,_=done(start('standin-'+k)); say(k,r['outcome']==want and not r.get('outside') and (k!='text' or 300<=r['word_ms']<2000),r)
if os.path.exists(bundle('ours')):
    os.makedirs(RUN+'/ours',exist_ok=True)
    with profile('ours','small',notes()['small']):
        r,_=done(start('ours')); say('our own app',r['outcome']=='ok' and not real_files(r),r)
x='/Users/x/Library/Application Support/'; say('files of the real apps are seen',real_files({'outside':[x+'obsidian/a',x+'Code/User/b',x+'Other/c']})==[x+'obsidian/a',x+'Code/User/b'],{})
# Side by side: these are amounts.
ps={k:start('standin-'+k,'--memory') for k in('text','busy','web','dialog')}; m={k:done(p)[0] for k,p in ps.items()}
say('50 MB',50<m['text'].get('memory_mb',0)<110 and m['text']['cpu_ms_in_10s']<500,m['text'])
say('250 MB and one busy core',190<m['busy'].get('memory_mb',0)-m['text'].get('memory_mb',0)<215 and 8000<m['busy']['cpu_ms_in_10s']<10500,m['busy'])
say("WebKit's helpers counted",m['web'].get('processes',0)>=3,m['web'])
say('dialog in a memory run',m['dialog']['outcome']=='dialog',m['dialog'])
# Someone comes back in the middle; someone was never away; the tool itself is told to stop.
write(T,'9000000'); p=start('standin-never','--memory',tool='measure-test'); time.sleep(3); n=len(alive()); write(T,'0'); t=time.time(); r,c=done(p)
say('input during a run',n>0 and c==3 and r['outcome']=='input' and time.time()-t<4 and not alive(),r)
r,c=done(start('standin-text',tool='measure-test')); say('not quiet',c==3 and r['outcome']=='not quiet' and 'window_ms' not in r,r)
p=start('standin-never','--memory'); time.sleep(3); p.send_signal(signal.SIGTERM); r,c=done(p); say('told to stop',c==3 and not alive(),r)
# rounds.py goes on where it stopped and counts nothing twice.
shutil.rmtree(RUN+'/standin-text/profile')
o=RUN+'/test.json'; q=[sys.executable,HERE+'/rounds.py','--try','--out',o,'standin-text']
subprocess.run(q,check=True,stdout=subprocess.DEVNULL); subprocess.run(q,check=True,stdout=subprocess.DEVNULL)
say('goes on after a stop',len(json.load(open(o))['runs'])==3,{}); time.sleep(2); say('list of recent documents untouched',recent()==before,{}); say('nothing left running',not alive(),{})
sys.exit(bool(bad))
