"""Snapshot of everything the test must not change. state.py OUT"""
import hashlib,json,os,subprocess,sys,glob
H=os.path.expanduser('~'); L=H+'/Library/'
s={}
def add(p):
    st=os.lstat(p); k=p
    if os.path.islink(p): s[k]=['link',os.readlink(p)]
    elif os.path.isdir(p): s[k]=['dir',st.st_mtime_ns]
    elif not os.path.isfile(p): s[k]=['other',st.st_mtime_ns]
    else:
        try: h=hashlib.sha256(open(p,'rb').read()).hexdigest()
        except OSError as e: h=str(e.errno)
        s[k]=[st.st_size,st.st_mtime_ns,h]
def tree(p):
    if not os.path.lexists(p): s[p]=None; return
    add(p)
    if os.path.isdir(p) and not os.path.islink(p):
        for e in sorted(os.listdir(p)): tree(p+'/'+e)
for p in ['/Applications/SimpleMD.app',L+'Application Support/SimpleMD',H+'/.config/simplemd',L+'Preferences/com.jonathanreed.simplemd.plist',
  L+'Application Support/com.apple.sharedfilelist/com.apple.LSSharedFileList.ApplicationRecentDocuments/com.jonathanreed.simplemd.sfl4']: tree(p)
for d in ['Application Support','Caches','Preferences','Saved Application State','HTTPStorages','WebKit','LaunchAgents','Logs']:
    s['names '+d]=sorted(os.path.basename(x) for x in glob.glob(L+d+'/*') if 'simplemd' in x.lower() or os.path.basename(x)=='Electron')
r=subprocess.run(['/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister','-dump'],capture_output=True,text=True,errors='replace').stdout
s['launch services']=sorted({l.strip().split(' (0x')[0] for l in r.splitlines() if l.startswith('path:') and 'simplemd' in l.lower() and not l.rstrip().split(' (0x')[0].endswith('/blood/build/SimpleMD Blood.app')})
s['quick look']=sorted(l for l in subprocess.run(['pluginkit','-m','-v'],capture_output=True,text=True).stdout.splitlines() if 'simplemd' in l.lower())
js='ObjC.import("AppKit"); ObjC.unwrap($.NSWorkspace.sharedWorkspace.URLForApplicationToOpenURL($.NSURL.fileURLWithPath("%s")).path)'
for x in ('md','markdown','mdx'):
    f=os.path.dirname(os.path.abspath(__file__))+'/files/default.'+x; open(f,'a').close()
    s['default '+x]=subprocess.run(['osascript','-l','JavaScript','-e',js%f],capture_output=True,text=True).stdout.strip()
json.dump(s,open(sys.argv[1],'w'),indent=0); print(len(s),'entries',s['default md'],s['names Application Support'],len(s['launch services']))
