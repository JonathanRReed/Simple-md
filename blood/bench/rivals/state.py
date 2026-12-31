"""state.py OUT: everything the measuring must not change. Names, sizes, times and hashes, never contents."""
import hashlib,json,os,re,subprocess,sys,tempfile
H=os.path.expanduser('~'); L=H+'/Library/'; s={}
OURS=re.compile('typora|obsidian|markedit|vscode|^code$|simplemd-compare',re.I)
def add(p,deep=True):
    try: st=os.lstat(p)
    except OSError: s[p]=None; return
    if os.path.islink(p): s[p]=['link',os.readlink(p)]
    elif os.path.isdir(p):
        s[p]=['dir',st.st_mtime_ns]
        try: names=sorted(os.listdir(p)) if deep else []
        except OSError as e: names=[]; s[p].append(e.errno)
        for e in names: add(p+'/'+e)
    elif not os.path.isfile(p): s[p]=['other',st.st_mtime_ns]
    else:
        try: h=hashlib.sha256(open(p,'rb').read()).hexdigest()
        except OSError as e: h=str(e.errno)
        s[p]=[st.st_size,st.st_mtime_ns,h]
RECENT=L+'Application Support/com.apple.sharedfilelist/com.apple.LSSharedFileList.'
for p in ['/Applications/SimpleMD.app',L+'Application Support/SimpleMD',H+'/.config/simplemd',L+'Preferences/com.jonathanreed.simplemd.plist',
  RECENT+'ApplicationRecentDocuments/com.jonathanreed.simplemd.sfl4',RECENT+'RecentDocuments.sfl4',RECENT+'RecentApplications.sfl4',
  H+'/.vscode',H+'/.vscode-shared',H+'/.obsidian-cli.sock']: add(p)
for d in sorted(os.listdir(L))+['Preferences/ByHost','Application Support/com.apple.sharedfilelist/com.apple.LSSharedFileList.ApplicationRecentDocuments']:
    try: names=sorted(os.listdir(L+d))
    except OSError: continue
    # Only the name, never what is inside: other apps' containers (macOS would ask) and iCloud (Jonathan's own notes).
    for n in names:
        if OURS.search(n): add(L+d+'/'+n,d not in ('Containers','Group Containers','Mobile Documents','CloudStorage'))
    s['names '+d]=[n for n in names if OURS.search(n) or 'simplemd' in n.lower()]
dump=subprocess.run(['/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister','-dump'],capture_output=True,text=True,errors='replace').stdout
paths={l.split(':',1)[1].strip().split(' (0x')[0] for l in dump.splitlines() if l.startswith('path:')}
# Other helpers build "SimpleMD Blood.app" at any time. Our copies in rivals/run/ stay listed until macOS drops them: clean.sh names them.
s['launch services']=sorted(p for p in paths if re.search('typora|obsidian|markedit|visual studio code|vscode|simplemd',p,re.I) and not p.endswith('/blood/build/SimpleMD Blood.app') and '/simple-md-blood/rivals/run/' not in p)
s['quick look']=sorted(l for l in subprocess.run(['pluginkit','-m','-v'],capture_output=True,text=True).stdout.splitlines() if re.search('typora|obsidian|markedit|simplemd',l,re.I))
js='ObjC.import("AppKit"); var u=$.NSWorkspace.sharedWorkspace.URLForApplicationToOpenURL($.NSURL.fileURLWithPath("%s")); u.isNil() ? "" : ObjC.unwrap(u.path)'
with tempfile.TemporaryDirectory() as t:
    for x in ('md','markdown','mdx'):
        open(f'{t}/a.{x}','w').close()
        s['default '+x]=subprocess.run(['osascript','-l','JavaScript','-e',js%f'{t}/a.{x}'],capture_output=True,text=True).stdout.strip()
json.dump(s,open(sys.argv[1],'w'),indent=0); print(len(s),'entries, default md:',s['default md'],', Launch Services entries:',len(s['launch services']))
