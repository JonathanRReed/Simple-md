"""Where everything lives, and how each app is started. Used by make.py, rounds.py and test.py."""
import json,os,re,shutil
HERE=os.path.dirname(os.path.abspath(__file__))
R=os.path.expanduser('~/.t3/projects/simple-md-blood/rivals'); RUN=R+'/run'
ID='com.jonathanrreed.simplemd-compare'; WORD='Quillwort'
OURS=os.path.expanduser('~/.t3/projects/simple-md-blood/repo/blood/build/SimpleMD Blood.app')
SOURCE={'ours':OURS,'typora':R+'/typora/Typora/Typora.app','markedit':R+'/markedit/MarkEdit.app',
  'obsidian':R+'/obsidian/Obsidian 1.16.2-universal/Obsidian.app','vscode':R+'/vscode/Visual Studio Code.app'}
PROGRAM={'ours':'simplemd-blood','typora':'Typora','markedit':'MarkEdit','obsidian':'Obsidian','vscode':'Code'}
# Stand-ins for trying the tools: kind of window, delay in ms, MB. See standin.m.
STAND={'text':('text',300,50),'web':('web',300,0),'never':('never',200,0),'dialog':('dialog',200,0),'licence':('licence',200,0),'busy':('busy',200,250),
  'notypes':('document',0,0),'nonetypes':('document',0,0)}
for k in STAND: SOURCE['standin-'+k]='Standin.app'; PROGRAM['standin-'+k]='standin'
APPS=('ours','typora','markedit','obsidian','vscode')
NO_RECENTS=('typora','markedit','standin-nonetypes','standin-web')     # the document apps, and WebKit to see that it still works
COCOA=['-ApplePersistenceIgnoreState','YES','-NSQuitAlwaysKeepsWindows','NO','-NSRecentDocumentsLimit','0']     # for AppKit's document apps: no old windows
KINDS=('small','five','mdx')
# Every app folder: run/NAME/App.app and run/NAME/h, its home. Short names: VS Code's socket path may have 103 letters.
def bundle(a): return f'{RUN}/{a}/{os.path.basename(SOURCE[a])}'
def home(a): return f'{RUN}/{a}/h'
def note(a,kind):
    # Obsidian lists no .mdx files, and VS Code's preview is only for Markdown: both get the same text as .md.
    ext='.mdx' if kind=='mdx' and a not in ('obsidian','vscode') else '.md'
    return f'{home(a)}/notes/{kind}/note{ext}'
def write(p,x):
    os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w').write(x if isinstance(x,str) else json.dumps(x))
def real_files(r):
    """Files of the real apps that a run had open: always a reason to stop. Apple's own helpers may open their own."""
    return [x for x in r.get('outside',[]) if re.search('typora|obsidian|markedit|vscode|/Code/|simplemd',x,re.I)]
def env(a):
    h=home(a); e={'HOME':h,'CFFIXED_USER_HOME':h,'TMPDIR':f'{RUN}/{a}/t/','USER':os.environ['USER'],'LOGNAME':os.environ['USER'],
      'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','SHELL':'/bin/zsh','LANG':'en_US.UTF-8'}     # nothing else: T3 Code's own Electron settings would reach the apps
    if a=='ours': e['SIMPLEMD_BLOOD_HOME']=h+'/blood'
    return e
def command(a,kind):
    """Puts the app's own settings back as they were and gives the command line."""
    h=home(a); n=note(a,kind); p=f'{bundle(a)}/Contents/MacOS/{PROGRAM[a]}'; os.makedirs(f'{RUN}/{a}/t',exist_ok=True)
    if a.startswith('standin-'):
        k,ms,mb=STAND[a[8:]]
        return [p,n,*COCOA] if k=='document' else [p,k,str(ms),str(mb),n]
    if a=='obsidian':
        d=h+'/Library/Application Support/obsidian'; v=os.path.dirname(n); vid={'small':'a','five':'b','mdx':'c'}[kind]*16
        write(d+'/obsidian.json',{'updateDisabled':True,'vaults':{k*16:{'path':os.path.dirname(note(a,x)),'ts':1,**({'open':True} if x==kind else {})} for k,x in zip('abc',KINDS)}})
        write(v+'/.obsidian/app.json',{'defaultViewMode':'preview'})
        write(v+'/.obsidian/workspace.json',{'main':{'id':'1'*16,'type':'split','direction':'vertical','children':[{'id':'2'*16,'type':'tabs','children':[
            {'id':'3'*16,'type':'leaf','state':{'type':'markdown','state':{'file':os.path.basename(n),'mode':'preview','source':False}}}]}]},'active':'3'*16,'lastOpenFiles':[os.path.basename(n)]})
        return [p,'--user-data-dir='+d,'--use-mock-keychain']
    if a=='vscode':
        d=f'{RUN}/{a}/d'; write(h+'/.zshrc','')
        write(d+'/User/settings.json',{'workbench.editorAssociations':{'*.md':'vscode.markdown.preview.editor'},'telemetry.telemetryLevel':'off','telemetry.feedback.enabled':False,
          'update.mode':'none','update.showReleaseNotes':False,'extensions.autoUpdate':False,'extensions.autoCheckUpdates':False,'workbench.startupEditor':'none','workbench.enableExperiments':False,
          'workbench.welcomePage.experimentalOnboarding':False,'workbench.welcomePage.walkthroughs.openOnInstall':False,'security.workspace.trust.enabled':False,
          'window.restoreWindows':'none','chat.disableAIFeatures':True,'editor.accessibilitySupport':'off','npm.fetchOnlinePackageInfo':False})
        return [p,'--user-data-dir='+d,f'--extensions-dir={RUN}/{a}/x','--use-mock-keychain','--use-inmemory-secretstorage','--skip-welcome','--skip-release-notes','--disable-telemetry','--disable-updates','--disable-workspace-trust','--skip-add-to-recently-opened','--new-window',n]
    if a=='markedit': write(h+'/Documents/settings.json',{'general.checksForUpdates':False})
    if a in ('typora','markedit'): return [p,n,*COCOA]
    return [p,n]
