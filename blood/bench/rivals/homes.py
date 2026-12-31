"""Known app locations. Never follow links or read private profiles."""
from pathlib import Path
import os
import stat
import subprocess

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
            visit(path, name in PRIVATE)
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
    result['defaults'] = {}
    for ext in ('md', 'markdown', 'mdx'):
        js = ('ObjC.import("AppKit"); ObjC.unwrap($.NSWorkspace.sharedWorkspace.URLForApplicationToOpenURL('
              f'$.NSURL.fileURLWithPath("example.{ext}")).path)')
        result['defaults'][ext] = subprocess.check_output(['osascript', '-l', 'JavaScript', '-e', js], text=True).strip()
    return result


def differences(before, after):
    for app in before:
        old, new = before[app], after[app]
        for key in sorted(old.keys() | new.keys()):
            if old.get(key) != new.get(key):
                yield ('new' if key not in old else 'missing' if key not in new else 'changed'), app, key


def remove_new(home, app, before, after):
    # Refuse partial, edited or stale inventories. A newly arrived child prevents rmdir.
    if before.get(app) != {} or not after.get(app):
        return
    current = snapshot(home, app)
    allowed = [home/name for name in roots(app) if name not in PRIVATE]
    for name, item in sorted(current.items(), key=lambda entry: -len(Path(entry[0]).parts)):
        path = Path(name)
        if after[app].get(name) != item or not any(path == p or p in path.parents for p in allowed):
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
