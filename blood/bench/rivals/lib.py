"""Generated files and command lines for the hosted Mac jobs."""
from contextlib import contextmanager
import json, os, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.environ.get('COMPARE_DIR', '')
ID = 'org.example.markdown-measurements'
WORD = 'Sunflower'
SOURCE = {'ours': 'SimpleMD Blood.app', 'markedit': 'MarkEdit.app',
          'obsidian': 'Obsidian.app', 'vscode': 'Visual Studio Code.app', 'release': 'SimpleMD.app'}
PROGRAM = {'ours': 'simplemd-blood', 'markedit': 'MarkEdit', 'obsidian': 'Obsidian', 'vscode': 'Code', 'release': 'SimpleMD'}
APPS = tuple(SOURCE)
KINDS = ('small', 'five', 'mdx')


def require_runner():
    required = {'GITHUB_ACTIONS': 'true', 'RUNNER_OS': 'macOS', 'RUNNER_ENVIRONMENT': 'github-hosted'}
    if not all(os.getenv(k) == v for k, v in required.items()) or not RUN.startswith('/tmp/notes.'):
        raise SystemExit('Requires a GitHub-hosted Mac')


# Stand-ins for trying the tools: kind of window, delay in ms, MB. See standin.m.
STAND={'text':('text',300,50),'web':('web',300,0),'never':('never',200,0),'dialog':('dialog',200,0),'licence':('licence',200,0),'busy':('busy',200,250),
  'notypes':('document',0,0),'nonetypes':('document',0,0)}
for k in STAND: SOURCE['standin-'+k]='Standin.app'; PROGRAM['standin-'+k]='standin'
NO_RECENTS=('standin-nonetypes','standin-web')
COCOA=['-ApplePersistenceIgnoreState','YES','-NSQuitAlwaysKeepsWindows','NO','-NSRecentDocumentsLimit','0']     # for AppKit's document apps: no old windows


def bundle(a):
    if a == 'ours':
        return os.path.abspath(HERE + '/../../build/' + SOURCE[a])
    return f'{RUN}/{a}/{SOURCE[a]}'


def notes():
    line=lambda i:f'Paragraph {i} is about the **river**, the _old mill_ and [a page](https://example.org/{i}). Some `code {i}` and plain words follow, so that every line is a bit different.\n\n'
    head=f'# {WORD} by the water\n\nA flower grows near the bank.\n\n'
    def fill(start,size,extra=lambda i:''):
        out=[start]; n=len(start); i=0
        while n<size: s=line(i)+extra(i); out.append(s); n+=len(s); i+=1
        return (''.join(out)[:size].rsplit('\n\n',1)[0]+'\n').ljust(size, '\n')
    more=lambda i:f'## Part {i}\n\n- one\n- two\n\n```text\nPart {i}\n```\n\n' if i%8==0 else ''
    jsx=lambda i:f'<Card title="Card {i}" size={{{i}}}>\n\nText **inside** card {i}.\n\n</Card>\n\n' if i%5==0 else ''
    # The caret after Meadow is exactly halfway through the same note in all modes.
    five = fill(head,5_000_000,more)
    middle = 2_500_000
    marker = '\n\nMeadow'
    i = middle - len(marker)
    five = (five[:i] + marker + '\n\n' + five[i:])[:len(five)]
    return {'small':fill(head,1450),'five':five,'mdx':fill(head,100_000,jsx)}


@contextmanager
def profile(a, kind, body):
    # Fail on a stale profile. Keep the socket path short enough for VS Code.
    path = f'{RUN}/{a}/profile'
    os.makedirs(path)
    try:
        write(note(a, kind), body)
        yield
    finally:
        shutil.rmtree(path)


def home(a): return f'{RUN}/{a}/profile/h'
def note(a,kind):
    # Obsidian lists no .mdx files, and VS Code's preview is only for Markdown: both get the same text as .md.
    ext='.mdx' if kind=='mdx' and a not in ('obsidian','vscode') else '.md'
    return f'{home(a)}/notes/{kind}/note{ext}'
def write(p,x):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p, 'w') as f: f.write(x if isinstance(x,str) else json.dumps(x))
def real_files(r):
    """Files of the real apps that a run had open: always a reason to stop. Apple's own helpers may open their own."""
    return [x for x in r.get('outside',[]) if re.search('obsidian|markedit|vscode|/Code/|simplemd',x,re.I)]
def env(a):
    h=home(a); e={'HOME':h,'CFFIXED_USER_HOME':h,'TMPDIR':f'{RUN}/{a}/profile/t/','USER':os.environ['USER'],'LOGNAME':os.environ['USER'],
      'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','SHELL':'/bin/zsh','LANG':'en_US.UTF-8'}
    # SIMPLEMD_BLOOD_HOME would skip normal startup work such as checking login items.
    if a.startswith('standin-'): e['RUNNER_ENVIRONMENT']=os.getenv('RUNNER_ENVIRONMENT', '')
    return e
def command(a,kind,typing=False):
    """Puts the app's own settings back as they were and gives the command line."""
    h=home(a); n=note(a,kind); p=f'{bundle(a)}/Contents/MacOS/{PROGRAM[a]}'; os.makedirs(f'{RUN}/{a}/profile/t',exist_ok=True)
    if a.startswith('standin-'):
        k,ms,mb=STAND[a[8:]]
        return [p,n,*COCOA] if k=='document' else [p,k,str(ms),str(mb),n]
    if a=='obsidian':
        d=h+'/Library/Application Support/obsidian'; v=os.path.dirname(n)
        write(d+'/obsidian.json',{'updateDisabled':True,'vaults':{'a'*16:{'path':v,'ts':1,'open':True}}})
        view = 'source' if typing else 'preview'
        write(v+'/.obsidian/app.json',{'defaultViewMode':view, 'livePreview':not typing})
        write(v+'/.obsidian/workspace.json',{'main':{'id':'1'*16,'type':'split','direction':'vertical','children':[{'id':'2'*16,'type':'tabs','children':[
            {'id':'3'*16,'type':'leaf','state':{'type':'markdown','state':{'file':os.path.basename(n),'mode':view,'source':typing}}}]}]},'active':'3'*16,'lastOpenFiles':[os.path.basename(n)]})
        return [p,'--user-data-dir='+d,'--use-mock-keychain']
    if a=='vscode':
        d=f'{RUN}/{a}/profile/d'; write(h+'/.zshrc','')
        write(d+'/User/settings.json',{'workbench.editorAssociations':{} if typing else {'*.md':'vscode.markdown.preview.editor'},'telemetry.telemetryLevel':'off','telemetry.feedback.enabled':False,
          'update.mode':'none','update.showReleaseNotes':False,'extensions.autoUpdate':False,'extensions.autoCheckUpdates':False,'workbench.startupEditor':'none','workbench.enableExperiments':False,
          'workbench.welcomePage.experimentalOnboarding':False,'workbench.welcomePage.walkthroughs.openOnInstall':False,
          'window.restoreWindows':'none','chat.disableAIFeatures':True,'npm.fetchOnlinePackageInfo':False})
        return [p,'--user-data-dir='+d,f'--extensions-dir={RUN}/{a}/profile/x','--use-mock-keychain','--use-inmemory-secretstorage','--skip-welcome','--skip-release-notes','--disable-telemetry','--disable-updates','--skip-add-to-recently-opened','--new-window',n]
    if a=='markedit':
        write(h+'/Documents/settings.json',{'general.updateBehavior':'never'})
        return [p,n,*COCOA,'-updater.completely-disabled','YES']
    if a in ('ours', 'release'):
        folder = 'simplemd' if a == 'release' else 'simplemd-blood'
        write(f'{h}/.config/{folder}/config', 'auto-update = false\nmode = source\n')
        if a == 'release':
            return [p,'--user-data-dir='+h+'/Library/Application Support/SimpleMD','--use-mock-keychain',n]
    return [p,n]
