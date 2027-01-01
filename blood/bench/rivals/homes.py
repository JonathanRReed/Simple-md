"""Known app locations. Never follow links or read private profiles."""
from pathlib import Path
import hashlib
import json
import os
import plistlib
import lib
import stat
import subprocess
import tempfile
import time
from urllib.parse import unquote, urlsplit
from xml.parsers.expat import ExpatError

from lib import SOURCE
from prepare import verify

IDS = dict(ours='com.jonathanrreed.simplemd-blood', release='com.jonathanreed.simplemd',
           obsidian='md.obsidian', vscode='com.microsoft.VSCode', markedit='app.cyan.markedit',
           zed='dev.zed.Zed', zettlr='com.zettlr.app', marktext='com.github.marktext.marktext',
           macdown='app.macdown.macdown3000')
EXTRA = dict(ours=['.config/simplemd-blood'], release=['.config/simplemd'],
             vscode=['.vscode'], zed=['.config/zed', '.zed'],
             macdown=['Library/Application Support/MacDown', 'Library/Preferences/com.uranusjr.macdown.plist'])
PRIVATE = {'.vscode', 'Library/Application Support/Code', 'Library/Application Support/obsidian', 'Library/Preferences/md.obsidian.plist',
           '.config/simplemd', 'Library/Application Support/SimpleMD'}
# macOS made these for the measured copies on January 1, 2027, and protects them from removal. They aren't the owner's.
LEFT = {f'Library/{folder}/{name}' for name in
        ('app.cyan.markedit', 'app.cyan.markedit.quicklook-extension', 'group.app.cyan.markedit',
         'md.obsidian.quicklook', 'app.macdown.macdown3000.QuickLook')
        for folder in ('Group Containers' if name.startswith('group.') else 'Containers', 'Application Scripts')}
REGISTER = '/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister'
RECENT = 'Library/Application Support/com.apple.sharedfilelist/com.apple.LSSharedFileList.ApplicationRecentDocuments/'


# The system's own list of recent documents, shared by all apps.
RECENT_ALL = 'Library/Application Support/com.apple.sharedfilelist/com.apple.LSSharedFileList.RecentDocuments.sfl4'


def recent(name):
    return name == RECENT_ALL or name.startswith(RECENT) and name.endswith('.sfl4')


def recent_only_ours(backup, current, run):
    """Unknown archives, bookmark blobs and mixed changes must stay untouched."""
    if not run or not Path(run).is_absolute():
        return False
    root = Path(run).resolve()
    def others(raw):
        doc = plistlib.loads(raw)
        entries = doc.pop('items')
        if not isinstance(entries,list):
            raise ValueError
        retained, own = [], []
        for entry in entries:
            value = entry
            if isinstance(entry,dict):
                fields = set(entry) & {'path','URL','url'}
                if len(fields)!=1 or 'Bookmark' in entry or 'bookmark' in entry:
                    raise ValueError
                value = entry[fields.pop()]
            if not isinstance(value,str):
                raise ValueError
            if value.startswith('file:'):
                url = urlsplit(value)
                if url.netloc not in ('','localhost') or url.query or url.fragment:
                    raise ValueError
                value = unquote(url.path,errors='strict')
            path = Path(value)
            if not path.is_absolute() or '..' in path.parts:
                raise ValueError
            if root not in path.parents or root not in path.resolve().parents:
                retained.append(entry)
            else:
                own.append(entry)
        return doc, retained, own
    try:
        old, new = others(backup), others(current)
        return old[:2]==new[:2] and old[2]!=new[2]
    except (ValueError,KeyError,TypeError,AttributeError,OSError,RuntimeError,ExpatError,plistlib.InvalidFileException):
        return False


class Kept:
    """Copies of the files on this Mac that an app is known to change. They go back after every launch."""

    def __init__(self, home, folder):
        folder.mkdir(mode=0o700, parents=True)
        self.tried = set()
        self.home, self.folder, self.hashes = home.resolve(), folder, {}
        for name in sorted(changeable(home)):
            copy = folder/name
            copy.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            subprocess.run(['cp', '-p', home/name, copy], check=True, capture_output=True)
            self.hashes[name] = verify(copy, verify(home/name))
        (folder/'hashes.json').write_text(json.dumps(self.hashes, indent=2)+'\n')

    @classmethod
    def reopen(cls, home, copies, piece):
        name = piece['backup']
        if name in ('.','..','') or Path(name).name != name:
            raise ValueError('Invalid backup folder')
        folder = lib.direct_directory(copies/name,copies)
        index = lib.direct_file(folder/'hashes.json',folder).read_bytes()
        if hashlib.sha256(index).hexdigest() != piece['backup_hash']:
            raise ValueError('Backup index changed')
        kept = cls.__new__(cls)
        kept.home, kept.folder, kept.hashes = home,folder,json.loads(index)
        kept.tried = {n for n in kept.hashes if recent(n)}
        for n,digest in kept.hashes.items():
            verify(lib.direct_file(folder/n,folder),digest)
        return kept

    def wrong(self):
        changed = []
        for name,digest in self.hashes.items():
            path = self.home/name
            try:
                if path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and verify(path)==digest:
                    continue
            except OSError:
                if not recent(name):
                    raise
            changed.append(name)
        return changed

    def restore(self, wait=1.5, *, guard, app=None, interval=None):
        """Put back what differs. The services that own these files may write once more, so look again later."""
        touched = set()
        for _ in range(4):
            wrong = self.wrong()
            for name in wrong:
                if interval is not None:
                    path = self.home/name
                    # Every app writes to the list of recent documents.
                    if (not interval or name not in [RECENT_ALL, *roots(app)] or path.resolve() != path
                            or not path.is_file() or path.stat().st_nlink != 1
                            or not during(path.stat().st_mtime_ns, [interval])):
                        continue
                guard()
                if interval is not None and (path.resolve() != path or not path.is_file()
                        or path.stat().st_nlink != 1 or not during(path.stat().st_mtime_ns, [interval])):
                    continue
                if self._put_back(name,guard):
                    touched.add(name)
            if touched:
                time.sleep(wait)
            if not any(n not in self.tried for n in self.wrong()):
                break
        return sorted(touched), self.wrong()


    def _put_back(self, name, guard):
        try:
            if recent(name):
                if name in self.tried:
                    return False
                self.tried.add(name)
                path = lib.direct_file(self.home/name,self.home)
                backup = lib.direct_file(self.folder/name,self.folder).read_bytes()
                raw = path.read_bytes()
                if (hashlib.sha256(backup).hexdigest()!=self.hashes[name]
                        or not recent_only_ours(backup,raw,lib.RUN)):
                    return False
                guard()
                if lib.direct_file(path,self.home).read_bytes()!=raw:
                    return False
            subprocess.run(['cp', '-p', self.folder/name, self.home/name], check=True, capture_output=True)
            return True
        except (OSError, ValueError, subprocess.CalledProcessError):
            print('Pending restore', name)  # The end-of-piece comparison decides.

    def retry(self, launches, guard):
        # This is a separate repair of backed-up service files only. Never
        # widen the launch intervals used for file removal.
        for name in self.wrong():
            if name in self.tried:
                continue
            path = self.home/name
            if path.resolve() != path or not path.is_file() or path.stat().st_nlink != 1:
                continue
            stamp = path.stat().st_mtime_ns
            if not any((name == RECENT_ALL or name in roots(app)) and
                       during(stamp, spans)
                       for app,spans in launches.items()):
                continue
            print('Retrying late system write', name)
            guard()
            if path.resolve() == path and path.is_file() and path.stat().st_nlink == 1 and path.stat().st_mtime_ns == stamp:
                self._put_back(name,guard)
        return self.wrong()


def changeable(home):
    """Files that exist here and that the hosted check saw the apps change."""
    home = home.resolve()
    names = {RECENT_ALL} | {n for a, ident in IDS.items() if a != 'release'
                            for n in (RECENT+ident.lower()+'.sfl4', f'Library/Preferences/{ident}.plist')}
    return {n for n in names if (home/n).resolve() == home/n and (home/n).is_file() and (home/n).stat().st_nlink == 1}


def tree(path, failed=None):
    """Names, sizes and times below a private folder, as one hash. Nothing in it is opened."""
    lines = []
    for folder, dirs, files in os.walk(path, onerror=failed):
        for name in dirs+files:
            s = os.lstat(os.path.join(folder, name))
            lines.append(f'{os.path.join(folder, name)}\0{s.st_size}\0{s.st_mtime_ns}\0{s.st_ino}')
    return hashlib.sha256('\n'.join(sorted(lines)).encode('utf-8', 'surrogateescape')).hexdigest()


def simplemd_trees(home):
    """The installed SimpleMD's two folders, for one piece of the diary set. Its owner may use the app between pieces."""
    def failed(error):
        raise error
    result = {}
    for name in ('.config/simplemd', 'Library/Application Support/SimpleMD'):
        path = home/name
        if path.resolve() != path:
            raise ValueError('Indirect SimpleMD profile')
        try:
            s = path.lstat()
        except FileNotFoundError:
            result[name] = None
            continue
        if not stat.S_ISDIR(s.st_mode):
            raise ValueError('Expected a SimpleMD profile directory')
        result[name] = [s.st_size, s.st_mtime_ns, tree(path, failed)]
    return result


def owner_roots(home, back):
    """The hosted check may create new roots, never use the owner's."""
    return {name for app in IDS for name in roots(app) if name not in back and name not in LEFT and
            (name in PRIVATE or (home/name).is_symlink() or (home/name).exists())}


def in_tree(name, folders):
    name = name.casefold()
    return any(name == p.casefold() or name.startswith(p.casefold()+'/') for p in folders)


def private_files(paths, home, own, owners=()):
    """Open files of a run that belong to the person at this Mac: anything of theirs outside Library, and other apps' profiles."""
    found = []
    for path in paths:
        if not path.startswith(str(home)+'/') or path.startswith(str(own)+'/'):
            continue
        name = path[len(str(home))+1:]
        if name in PRIVATE | set(owners) and not name.endswith(('.plist','.binarycookies','.sfl4')):
            continue  # Listing a root directory is not a read of its contents.
        if (not name.startswith(('Library/', '.')) or name.startswith('Library/Mobile Documents/')
                or in_tree(name, owners) or in_tree(name, (p for p in PRIVATE if not p.endswith('.plist')))):
            found.append(path)
    return found


def roots(app, identifier=None):
    ident = identifier or IDS[app]
    name = dict(vscode='Code', obsidian='obsidian').get(app, Path(SOURCE[app]).stem)
    paths = set(EXTRA.get(app, []))
    for folder in ('Application Support', 'Caches', 'Logs', 'HTTPStorages', 'WebKit'):
        for key in (name, ident):
            paths.add(f'Library/{folder}/{key}')
    paths.update([f'Library/Containers/{ident}', f'Library/Preferences/{ident}.plist',
                  f'Library/Saved Application State/{ident}.savedState', f'Library/LaunchAgents/{ident}.plist',
                  f'Library/HTTPStorages/{ident}.binarycookies', RECENT+ident.lower()+'.sfl4'])
    return sorted(paths)


def snapshot(home, app):
    files = {}

    def visit(path, opaque=False, backed=False):
        try:
            s = path.lstat()
            item = [s.st_size, s.st_mtime_ns, s.st_ino]
            if opaque or stat.S_ISLNK(s.st_mode):
                files[str(path)] = ['private' if opaque else 'link', *item]
            elif stat.S_ISDIR(s.st_mode):
                files[str(path)] = ['dir', *item]
                for child in path.iterdir():
                    visit(child)
            elif stat.S_ISREG(s.st_mode):
                if backed and s.st_nlink == 1:
                    files[str(path)] = ['file', *item, verify(path)]
                else:
                    files[str(path)] = ['metadata', *item, s.st_ctime_ns]
            else:
                files[str(path)] = ['other', *item]
        except FileNotFoundError:
            pass
        except OSError:
            files[str(path)] = ['unreadable']

    for name in roots(app):
        path = home/name
        if path.parent.resolve() != path.parent:
            files[str(path)] = ['indirect']
        else:
            visit(path, app == 'release' or name in PRIVATE or name.startswith('Library/Containers/'),
                  name == f'Library/Preferences/{IDS[app]}.plist' or name.startswith(RECENT))
    for folder in ([Path('/Applications'), home/'Applications'] if home == Path.home() else [home/'Applications']):
        visit(folder/SOURCE[app], True)
    return files


def state(home):
    result = {a: snapshot(home, a) for a in IDS}
    registrations = subprocess.check_output([REGISTER, '-dump'], text=True, errors='replace')
    plugins = subprocess.check_output(['pluginkit', '-m', '-v'], text=True, errors='replace')
    for app, ident in IDS.items():
        # Inventory additional names, without following or cleaning them.
        keys = (ident.lower(), Path(SOURCE[app]).stem.lower())
        for folder in ('Caches', 'Application Support', 'Preferences', 'Preferences/ByHost', 'Logs',
                       'Containers', 'Group Containers', 'HTTPStorages', 'WebKit', 'Saved Application State'):
            parent = home/'Library'/folder
            if parent.resolve() != parent:
                continue
            try:
                for path in parent.iterdir():
                    if any(k in path.name.lower() for k in keys) and str(path) not in result[app]:
                        item = path.lstat()
                        result[app][str(path)] = ['name', item.st_size, item.st_mtime_ns]
            except FileNotFoundError:
                pass
        paths = [line.split('path:', 1)[1].split(' (0x')[0].strip() for line in registrations.splitlines()
                 if line.startswith('path:') and SOURCE[app].lower() in line.lower()]
        for path in paths:
            result[app]['registered '+path] = ['registered']
        for line in plugins.splitlines():
            if ident.lower() in line.lower() or SOURCE[app].lower() in line.lower():
                result[app]['plugin '+line.strip()] = ['plugin']
    result['private'] = {n: tree(home/n) for n in PRIVATE
                         if not n.endswith('.plist') and (home/n).resolve() == home/n and (home/n).is_dir()}
    result['shared'] = {}
    shared = home/RECENT_ALL
    if shared.resolve() != shared:
        result['shared'][RECENT_ALL] = ['indirect']
    elif shared.exists():
        # By content: a list that was put back is a new file.
        result['shared'][RECENT_ALL] = ['name', verify(shared) if shared.is_file() and shared.stat().st_nlink == 1 else 'not a file']
    result['defaults'] = {}
    with tempfile.TemporaryDirectory() as folder:
        for ext in ('md', 'markdown', 'mdx'):
            # The system only answers for a file that exists.
            path = Path(folder, 'example.'+ext)
            path.touch()
            js = ('ObjC.import("AppKit"); const url = $.NSWorkspace.sharedWorkspace.URLForApplicationToOpenURL('
                  f'$.NSURL.fileURLWithPath({json.dumps(str(path))})); url.isNil() ? "none" : ObjC.unwrap(url.path)')
            app = subprocess.check_output(['osascript', '-l', 'JavaScript', '-e', js], text=True).strip()
            if not app:
                raise OSError('no answer about the default app')
            result['defaults'][ext] = app
    return result


def bundles(app):
    """Visit real nested bundles by full path, never the targets of links."""
    yield app
    for parent, dirs, _ in os.walk(app, followlinks=False):
        for name in sorted(dirs):
            path = Path(parent)/name
            if path.suffix in ('.app','.appex') and not path.is_symlink():
                yield path


def protected(home, app, bundle):
    """Exact container names declared by the measured copy and its extensions."""
    result = set()
    main = IDS[app]
    for path in bundles(bundle):
        if path != bundle and path.suffix != '.appex':
            continue
        info = path/'Contents/Info.plist'
        if not info.is_file() or info.resolve() != info:
            continue
        ident = plistlib.loads(info.read_bytes()).get('CFBundleIdentifier','')
        if path == bundle and ident != main:
            raise ValueError('Wrong main bundle identifier')
        if path != bundle and not ident.startswith(main+'.'):
            continue
        if not ident or Path(ident).name != ident:
            raise ValueError('Invalid container identifier')
        result.add(str(home/'Library/Containers'/ident))
        output = subprocess.check_output(['codesign','-d','--xml','--entitlements','-',path],
                                         stderr=subprocess.DEVNULL, timeout=10)
        entitlements = plistlib.loads(output) if output else {}
        for group in entitlements.get('com.apple.security.application-groups', []):
            if not group or Path(group).name != group or group in ('.','..'):
                raise ValueError('Invalid group identifier')
            result.add(str(home/'Library/Group Containers'/group))
    return sorted(result)


def withdraw(app, *, guard=None, root=None):
    if not root and not lib.RUN:
        raise ValueError('No prepared folder')
    root = lib.prepared(root or lib.RUN)
    app = lib.direct_directory(app,root)
    if app.suffix != '.app' or not app.is_dir() or app == root:
        raise ValueError('Expected a direct app bundle in the prepared folder')
    if guard is None:
        # The preparation wrapper also calls withdraw before the first piece.
        from local import QuietGuard
        guard = QuietGuard()
    # Finder plug-ins first, then helpers, then the top-level app. The next
    # inventory checks the result, including already-absent registrations.
    for path in sorted(bundles(app),key=lambda p:(p.suffix != '.appex',-len(p.parts),str(p))):
        guard()
        lib.direct_directory(path,root)
        if path.suffix == '.appex':
            subprocess.run(['pluginkit', '-r', path], capture_output=True, timeout=30)
        else:
            subprocess.run([REGISTER, '-u', path], capture_output=True, timeout=60)


def plain(item):
    # A file that was put back has another inode. Its size, time and hash count.
    return item[:3]+item[4:] if item and item[0] == 'file' else item


def differences(before, after):
    for app in before.keys() | after.keys():
        old, new = before.get(app, {}), after.get(app, {})
        for key in sorted(old.keys() | new.keys()):
            if plain(old.get(key)) != plain(new.get(key)):
                yield ('new' if key not in old else 'missing' if key not in new else 'changed'), app, key


def remove_new(home, app, before, after, intervals=(), *, guard):
    # Only what a run added and nobody edited since. A newly arrived child prevents rmdir.
    if not intervals or app not in before or not after.get(app) or app == 'release':
        return
    current = snapshot(home, app)
    # macOS protects sandbox containers. They stay and are named.
    allowed = [home/name for name in roots(app) if not recent(name) and name not in PRIVATE and not name.startswith('Library/Containers/')
               and str(home/name) not in before[app] and created_during(home/name, intervals, birth_only=True)]
    # Check timestamps before removing any children, since removal changes
    # their parent's modification time. Recheck identity at deletion.
    approved = {name for name,item in current.items() if name not in before[app]
                and item[0] in ('file','metadata','dir') and after[app].get(name) == item
                and created_during(Path(name), intervals)}
    for name in sorted(approved, key=lambda n: -len(Path(n).parts)):
        item = current[name]
        path = Path(name)
        if not any(path == p or p in path.parents for p in allowed):
            continue
        if path.parent.resolve() != path.parent:
            continue
        try:
            if item[0] == 'metadata':
                s = path.lstat()
                if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or s.st_ctime_ns != item[4]:
                    continue
                digest = verify(path)
            elif item[0] == 'file':
                digest = item[4]
        except OSError:
            continue
        guard()
        if path.parent.resolve() != path.parent:
            continue
        try:
            s = path.lstat()
            if s.st_ino != item[3] or stat.S_ISLNK(s.st_mode):
                continue
            if item[0] == 'dir':
                path.rmdir()
            elif s.st_nlink == 1 and s.st_mtime_ns == item[2] and verify(path) == digest:
                path.unlink()
        except OSError:
            print('Kept', name)


def during(stamp, intervals):
    return any(start <= stamp <= end for start, end in intervals)


def created_during(path, intervals, *, birth_only=False):
    try:
        s = path.lstat()
    except OSError:
        return False
    # Never substitute ctime (metadata change) for creation.
    if not hasattr(s, 'st_birthtime'):
        return False
    born = getattr(s, 'st_birthtime_ns', round(s.st_birthtime * 1e9))
    return during(born, intervals) and (birth_only or during(s.st_mtime_ns, intervals))


def clean_piece(home, before, after, launches, *, guard):
    for app, intervals in launches.items():
        if app not in before or app not in IDS or app == 'release':
            continue
        remove_new(home,app,before,after,intervals,guard=guard)


def recent_change(home, app, name):
    if app == 'shared' and name == RECENT_ALL:
        return name
    if app in IDS:
        key = RECENT+IDS[app].lower()+'.sfl4'
        if name == str(home/key):
            return key


def unexplained(home, before, after, launches, containers=None, retained_recent=()):
    wrong = []
    retained = set()
    for change, app, name in differences(before, after):
        if recent_change(home,app,name) in retained_recent:
            continue
        old, new = before.get(app, {}).get(name), after.get(app, {}).get(name)
        if old and new and old[0] == new[0] == 'dir' and old[3] == new[3]:
            continue  # Adding and removing a child changes the directory timestamp.
        if app in IDS and change in ('new','changed'):
            path = Path(name)
            allowed = (containers or {}).get(app, [])
            if app in launches:
                allowed = [*allowed, str(home/'Library/Containers'/IDS[app])]
            container = next((p for p in allowed if path == Path(p) or Path(p) in path.parents), None)
            if container and (str(Path(container).relative_to(home)) in LEFT or (
                    container not in before.get(app,{}) and Path(container).resolve() == Path(container)
                    and Path(container).is_dir() and created_during(Path(container), launches.get(app,()), birth_only=True))):
                if container not in retained:
                    print('Protected container retained',container)
                    retained.add(container)
                continue
        wrong.append((change,app,name))
    return wrong
