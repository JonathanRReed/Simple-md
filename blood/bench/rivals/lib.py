"""Generated files and command lines for the hosted Mac jobs."""
from contextlib import contextmanager
from pathlib import Path
import json, os, re, shutil, stat

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.environ.get('COMPARE_DIR', '')
ID = 'org.example.markdown-measurements'
WORD = 'Sunflower'
SOURCE = {'ours': 'SimpleMD Blood.app', 'markedit': 'MarkEdit.app',
          'obsidian': 'Obsidian.app', 'vscode': 'Visual Studio Code.app', 'release': 'SimpleMD.app'}
PROGRAM = {'ours': 'simplemd-blood', 'markedit': 'MarkEdit', 'obsidian': 'Obsidian', 'vscode': 'Code', 'release': 'SimpleMD'}
SOURCE.update(zettlr='Zettlr.app', marktext='MarkText.app', zed='Zed.app', macdown='MacDown 3000.app')
PROGRAM.update(zettlr='Zettlr', marktext='MarkText', zed='zed', macdown='MacDown 3000')
VIEWS = {'vscode-source': 'vscode', 'ours-source': 'ours'}
for view, base in VIEWS.items():
    SOURCE[view], PROGRAM[view] = SOURCE[base], PROGRAM[base]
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


# A first launch of MacDown 3000 opens Help and copies the settings of the old MacDown. These are the
# defaults it then writes, so every launch counts as a later one. The settings service of macOS ignores
# the profile's home folder, so prepare.py puts them in the hosted Mac's own settings.
# https://github.com/schuyler/macdown3000/blob/v3000.0.9/MacDown/Code/Preferences/MPPreferences.m#L409-L428
# https://github.com/schuyler/macdown3000/blob/v3000.0.9/MacDown/Code/Application/MPMainController.m#L28-L40
MACDOWN = dict(firstVersionInstalled='3000.0.9', MPDidMigrateFromLegacyBundleIdentifier=True,
               extensionIntraEmphasis=False, extensionTables=True, extensionFencedCode=True,
               extensionFootnotes=True, editorBaseFontInfo=dict(name='Menlo-Regular', size=14.0),
               editorStyleName='Tomorrow+', editorHorizontalInset=15.0, editorVerticalInset=30.0,
               editorLineSpacing=3.0, editorSyncScrolling=True, htmlStyleName='GitHub2', documentZoomLevel=1.0)


COPIES = {}

def bundle(a):
    a = VIEWS.get(a, a)
    if a in COPIES:
        return str(COPIES[a])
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


# People mostly start an app that has run before. With this on, an app keeps its data folder between
# launches, one for each note. Everything stays inside the run's own folder.
KEEP = bool(os.environ.get('KEEP_PROFILES'))


def direct_directory(path, root=None):
    """Validate existing components before mkdir or rename. Never resolve away a link."""
    path = Path(path).absolute()
    if root is not None:
        parent = Path(root).absolute()
        path.relative_to(parent)
        if '..' in path.relative_to(parent).parts:
            raise ValueError(f'Path escapes prepared folder: {path}')
    for part in (*reversed(path.parents), path):
        # macOS aliases these two system parents. Neither may be our run folder.
        if part != path and str(part) in ('/var','/tmp') and part.resolve() == Path('/private')/part.name:
            continue
        try:
            mode = part.lstat().st_mode
        except FileNotFoundError:
            continue
        if not stat.S_ISDIR(mode):
            raise ValueError(f'Expected a direct directory: {part}')
    return Path(os.path.abspath(path))


def direct_file(path, root):
    path = Path(path).absolute()
    direct_directory(path.parent, root)
    try:
        item = path.lstat()
    except FileNotFoundError:
        return path
    if not stat.S_ISREG(item.st_mode) or item.st_nlink != 1:
        raise ValueError(f'Expected a direct file: {path}')
    return path


def check_profile_at(root,folder,kind):
    direct_directory(folder, root)
    for sub in ('t', 'd', 'x', 'h/Library', 'h/notes', 'h/notes/'+kind):
        direct_directory(Path(folder)/sub, root)
    for name in ('note.md','note.mdx'):
        direct_file(Path(folder)/'h/notes'/kind/name, root)


def prepared(directory):
    root = direct_directory(directory)
    direct_directory(root/'steps', root)
    direct_directory(root/'pictures', root)
    for app,name in SOURCE.items():
        direct_directory(root/app/name, root)
    if root.is_dir():
        for folder in root.iterdir():
            if folder.name not in (*SOURCE,'control'):
                continue
            direct_directory(folder,root)
            for profile in folder.iterdir():
                if profile.name == 'profile' or profile.name.startswith('kept-'):
                    for kind in (*KINDS,'diary','probe'):
                        check_profile_at(root,profile,kind)
    return root


@contextmanager
def profile(a, kind, body, typing=False):
    # Fail on a stale profile. Keep the socket path short enough for VS Code.
    path = f'{RUN}/{a}/profile'
    # Typing leaves unsaved words, which an app may open again. It always starts with an empty folder.
    keep = KEEP and not typing
    kept = f'{RUN}/{a}/kept-{kind}'
    root = direct_directory(RUN)
    base = VIEWS.get(a,a)
    if base in SOURCE:
        direct_directory(root/base/SOURCE[base],root)
    check_profile_at(root,path,kind)
    check_profile_at(root,kept,kind)
    if keep and os.path.isdir(kept):
        if os.path.exists(path):
            raise FileExistsError(path)
        os.rename(kept, path)
    else:
        os.makedirs(path)
    try:
        write(note(a, kind), body)
        yield
    finally:
        direct_directory(path,RUN)
        direct_directory(kept,RUN)
        if keep:
            os.rename(path, kept)
        else:
            shutil.rmtree(path)


def home(a): return f'{RUN}/{a}/profile/h'
def note(a,kind):
    # Obsidian lists no .mdx files, and VS Code's preview is only for Markdown: both get the same text as .md.
    ext='.mdx' if kind=='mdx' and a not in ('obsidian','vscode','vscode-source') else '.md'
    return f'{home(a)}/notes/{kind}/note{ext}'
def write(p,x):
    path = direct_file(p, RUN)
    path.parent.mkdir(parents=True,exist_ok=True)
    with os.fdopen(os.open(path, os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW, 0o600), 'w') as f:
        f.write(x if isinstance(x,str) else json.dumps(x))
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
    h=home(a); n=note(a,kind); p=f'{bundle(a)}/Contents/MacOS/{PROGRAM[a]}'
    direct_directory(f'{RUN}/{a}/profile/t',RUN).mkdir(exist_ok=True,parents=True)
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
    if a in ('vscode', 'vscode-source'):
        d=f'{RUN}/{a}/profile/d'; write(h+'/.zshrc','')
        write(d+'/User/settings.json',{'workbench.editorAssociations':{} if typing or a == 'vscode-source' else {'*.md':'vscode.markdown.preview.editor'},'telemetry.telemetryLevel':'off','telemetry.feedback.enabled':False,
          'update.mode':'none','update.showReleaseNotes':False,'extensions.autoUpdate':False,'extensions.autoCheckUpdates':False,'workbench.startupEditor':'none','workbench.enableExperiments':False,
          'workbench.welcomePage.experimentalOnboarding':False,'workbench.welcomePage.walkthroughs.openOnInstall':False,
          'window.restoreWindows':'none','chat.disableAIFeatures':True,'npm.fetchOnlinePackageInfo':False})
        return [p,'--user-data-dir='+d,f'--extensions-dir={RUN}/{a}/profile/x','--use-mock-keychain','--use-inmemory-secretstorage','--skip-welcome','--skip-release-notes','--disable-telemetry','--disable-updates','--skip-add-to-recently-opened','--new-window',n]
    if a=='markedit':
        write(h+'/Documents/settings.json',{'general.updateBehavior':'never'})
        return [p,n,*COCOA,'-updater.completely-disabled','YES']
    if a == 'zettlr':
        d = h+'/Library/Application Support/Zettlr'
        # Current version skips onboarding, system.checkForUpdates suppresses the hourly check.
        # https://github.com/Zettlr/Zettlr/blob/v4.11.1/source/app/service-providers/config/index.ts#L176-L239
        # https://github.com/Zettlr/Zettlr/blob/v4.11.1/source/app/service-providers/updates/index.ts#L348
        write(d+'/config.json', {'version': '4.11.1', 'system': {'checkForUpdates': False}})
        return [p, '--data-dir='+d, '--user-data-dir='+d, '--use-mock-keychain', n]
    if a == 'zed':
        # A file argument avoids the empty-workspace welcome screen.
        # https://github.com/zed-industries/zed/blob/v1.33.0/crates/zed/src/main.rs#L2009
        # https://github.com/zed-industries/zed/blob/v1.33.0/assets/settings/default.json#L1749-L1764
        d = h+'/zed'
        write(d+'/config/settings.json', {'auto_update': False, 'disable_ai': True,
                                          'telemetry': {'diagnostics': False, 'metrics': False}})
        return [p, '--user-data-dir', d, n]
    if a == 'macdown':
        # NSArgumentDomain applies only to this launch. Never import settings
        # into the owner's preferences before the measured app even starts.
        settings = [part for key, value in MACDOWN.items()
                    for part in ('-'+key, ('YES' if value else 'NO') if isinstance(value,bool) else str(value))]
        return [p, n, *COCOA, '-MPDisableUpdater', 'YES', *settings]
    if a in ('ours', 'ours-source', 'release'):
        folder = 'simplemd' if a == 'release' else 'simplemd-blood'
        write(f'{h}/.config/{folder}/config', 'auto-update = false\nmode = source\n')
        if a == 'ours-source':
            return [p, n+':1']  # Desk.launch_file selects Source at the requested line.
        if a == 'release':
            return [p,'--user-data-dir='+h+'/Library/Application Support/SimpleMD','--use-mock-keychain',n]
    return [p,n]
