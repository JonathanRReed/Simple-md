"""Known app locations. Never follow links or read private profiles."""
from pathlib import Path
import hashlib
import json
import os
import plistlib
import stat
import subprocess
import tempfile
import time

from lib import SOURCE
from prepare import verify

IDS = dict(ours='com.jonathanrreed.simplemd-blood', release='com.jonathanreed.simplemd',
           obsidian='md.obsidian', vscode='com.microsoft.VSCode', markedit='app.cyan.markedit',
           zed='dev.zed.Zed', zettlr='com.zettlr.app', marktext='com.github.marktext.marktext',
           macdown='app.macdown.macdown3000')
EXTRA = dict(ours=['.config/simplemd-blood'], release=['.config/simplemd'],
             vscode=['.vscode'], zed=['.config/zed', '.zed'],
             macdown=['Library/Application Support/MacDown', 'Library/Preferences/com.uranusjr.macdown.plist'])
PRIVATE = {'.vscode', 'Library/Application Support/obsidian', 'Library/Preferences/md.obsidian.plist',
           '.config/simplemd', 'Library/Application Support/SimpleMD'}
REGISTER = '/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister'
RECENT = 'Library/Application Support/com.apple.sharedfilelist/com.apple.LSSharedFileList.ApplicationRecentDocuments/'


# The system's own list of recent documents, shared by all apps.
RECENT_ALL = 'Library/Application Support/com.apple.sharedfilelist/com.apple.LSSharedFileList.RecentDocuments.sfl4'


class Kept:
    """Copies of the files on this Mac that an app is known to change. They go back after every launch."""

    def __init__(self, home, folder):
        folder.mkdir(mode=0o700, parents=True)
        self.home, self.folder, self.hashes = home, folder, {}
        for name in sorted(changeable(home)):
            copy = folder/name
            copy.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            subprocess.run(['cp', '-p', home/name, copy], check=True, capture_output=True)
            self.hashes[name] = verify(copy, verify(home/name))
        (folder/'hashes.json').write_text(json.dumps(self.hashes, indent=2)+'\n')

    def wrong(self):
        return [n for n, digest in self.hashes.items()
                if (self.home/n).resolve() != self.home/n or not (self.home/n).is_file() or verify(self.home/n) != digest]

    def restore(self, wait=1.5, *, app=None, interval=None):
        """Put back what differs. The services that own these files may write once more, so look again later."""
        touched = set()
        for _ in range(4):
            wrong = self.wrong()
            for name in wrong:
                if interval is not None:
                    path = self.home/name
                    if (not interval or name not in roots(app) or path.resolve() != path
                            or not path.is_file() or path.stat().st_nlink != 1
                            or not during(path.stat().st_mtime_ns, [interval])):
                        continue
                touched.add(name)
                subprocess.run(['cp', '-p', self.folder/name, self.home/name], check=True, capture_output=True)
            if touched:
                time.sleep(wait)
            if not self.wrong():
                break
        return sorted(touched), self.wrong()


def changeable(home):
    """Files that exist here and that the hosted check saw the apps change."""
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


def private_files(paths, home, own):
    """Open files of a run that belong to the person at this Mac: anything of theirs outside Library, and other apps' profiles."""
    found = []
    for path in paths:
        if not path.startswith(str(home)+'/') or path.startswith(str(own)+'/'):
            continue
        name = path[len(str(home))+1:]
        if (not name.startswith(('Library/', '.')) or name.startswith('Library/Mobile Documents/')
                or any(name == p or name.startswith(p+'/') for p in PRIVATE if not p.endswith('.plist'))):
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

    def visit(path, opaque=False):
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
                files[str(path)] = ['file', *item, verify(path)]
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
            visit(path, app == 'release' or name in PRIVATE)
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
    result['private'] = {n: tree(home/n) for n in ('.vscode', 'Library/Application Support/obsidian') if (home/n).is_dir()}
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


def withdraw(app):
    """Take an app's Finder previews and its registration out again. The app itself stays where it is."""
    # Both fail if there was nothing to take out. The comparison of the states afterwards is the proof.
    for extension in sorted((app/'Contents/PlugIns').glob('*.appex')):
        subprocess.run(['pluginkit', '-r', extension], capture_output=True, timeout=30)
    subprocess.run([REGISTER, '-u', app], capture_output=True, timeout=60)


def forget_settings(home, app, before):
    """Settings a run added. The settings service holds them too, and leaves an empty file when they are deleted."""
    path = home/f'Library/Preferences/{IDS[app]}.plist'
    if str(path) in before[app] or not path.is_file() or path.is_symlink():
        return
    subprocess.run(['defaults', 'delete', IDS[app]], capture_output=True, timeout=30)
    for _ in range(20):
        time.sleep(.2)
        if not path.exists() or plistlib.loads(path.read_bytes()) == {}:
            path.unlink(missing_ok=True)
            return
    print('Kept', path)


def plain(item):
    # A file that was put back has another inode. Its size, time and hash count.
    return item[:3]+item[4:] if item and item[0] == 'file' else item


def differences(before, after):
    for app in before.keys() | after.keys():
        old, new = before.get(app, {}), after.get(app, {})
        for key in sorted(old.keys() | new.keys()):
            if plain(old.get(key)) != plain(new.get(key)):
                yield ('new' if key not in old else 'missing' if key not in new else 'changed'), app, key


def remove_new(home, app, before, after):
    # Only what a run added and nobody edited since. A newly arrived child prevents rmdir.
    if app not in before or not after.get(app):
        return
    current = snapshot(home, app)
    # macOS protects sandbox containers. They stay and are named.
    allowed = [home/name for name in roots(app) if name not in PRIVATE and not name.startswith('Library/Containers/')]
    for name, item in sorted(current.items(), key=lambda entry: -len(Path(entry[0]).parts)):
        path = Path(name)
        if name in before[app] or after[app].get(name) != item or not any(path == p or p in path.parents for p in allowed):
            continue
        if path.parent.resolve() != path.parent or item[0] not in ('file', 'dir'):
            continue
        try:
            if item[0] == 'dir':
                path.rmdir()
            elif path.lstat().st_ino == item[3] and verify(path) == item[4]:
                path.unlink()
        except OSError:
            print('Kept', name)


def during(stamp, intervals):
    return any(start <= stamp <= end for start, end in intervals)


def created_during(path, intervals):
    try:
        s = path.lstat()
    except OSError:
        return False
    # Never substitute ctime (metadata change) for creation.
    if not hasattr(s, 'st_birthtime'):
        return False
    born = getattr(s, 'st_birthtime_ns', round(s.st_birthtime * 1e9))
    return during(born, intervals) and during(s.st_mtime_ns, intervals)


def clean_piece(home, before, after, launches):
    for app, intervals in launches.items():
        if app not in before or app not in IDS or app == 'release':
            continue
        # remove_new also checks the allowlist, links, baseline, inode and
        # current digest. Never hand it an unverified name as a candidate.
        approved = {name:item for name,item in after.get(app, {}).items()
                    if name not in before[app] and item[0] in ('file','dir')
                    and created_during(Path(name), intervals)}
        remove_new(home, app, before, {app:approved})


def unexplained(home, before, after, launches):
    wrong = []
    for change, app, name in differences(before, after):
        old, new = before.get(app, {}).get(name), after.get(app, {}).get(name)
        if old and new and old[0] == new[0] == 'dir' and old[3] == new[3]:
            continue  # Adding and removing a child changes the directory timestamp.
        if change == 'new' and app in launches and app in IDS:
            container = home/'Library/Containers'/IDS[app]
            path = Path(name)
            if (path == container or container in path.parents) and created_during(path, launches[app]):
                print('Protected container retained', path)
                continue
        wrong.append((change,app,name))
    return wrong
