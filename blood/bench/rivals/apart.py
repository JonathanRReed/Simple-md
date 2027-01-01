"""Disposable hosted Mac only. Collect names of files, never their contents."""
import os
from pathlib import Path
import plistlib
import re
import secrets
import signal
import stat
import subprocess
import sys
import threading
import time

import homes
import lib
import local
import prepare
import rounds


def seal(archive):
    # The run's files are public, the apps aren't all free to pass on.
    # Only the holder of the key to apart.pub can unpack them.
    env = dict(os.environ, APART_KEY=secrets.token_hex(32))
    subprocess.run(['/usr/bin/openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-salt', '-pass', 'env:APART_KEY',
                    '-in', archive, '-out', str(archive)+'.sealed'], check=True, timeout=120, env=env)
    subprocess.run(['/usr/bin/openssl', 'pkeyutl', '-encrypt', '-pubin', '-inkey', lib.HERE+'/apart.pub',
                    '-pkeyopt', 'rsa_padding_mode:oaep', '-out', str(archive)+'.key'],
                   input=env['APART_KEY'].encode(), check=True, timeout=30)
    archive.unlink()


def unseal(directory, key):
    for sealed in sorted(directory.glob('*.tar.sealed')):
        archive = sealed.with_suffix('')
        secret = subprocess.check_output(['/usr/bin/openssl', 'pkeyutl', '-decrypt', '-inkey', key,
                                          '-pkeyopt', 'rsa_padding_mode:oaep', '-in', str(archive)+'.key'])
        subprocess.run(['/usr/bin/openssl', 'enc', '-d', '-aes-256-cbc', '-pbkdf2', '-pass', 'env:APART_KEY',
                        '-in', sealed, '-out', archive], check=True, env=dict(os.environ, APART_KEY=secret.decode()))


def data_paths(apps):
    paths = set()
    for app in homes.IDS:
        paths.update(homes.roots(app))
        ident = apps[app].get('identifier')
        if ident and re.fullmatch(r'[A-Za-z0-9.-]+', ident):
            paths.update(homes.roots(app, ident))
    return paths


def seed(home, roots):
    for name in sorted(roots):
        path = home/name
        if path.parent.resolve() != path.parent:
            raise ValueError('indirect profile path')
        if path.suffix not in ('.plist', '.binarycookies', '.sfl4'):
            path = path/'sample.txt'
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_symlink() and not path.exists():
            with path.open('xb') as f:
                f.write(plistlib.dumps({'sample': True}) if path.suffix == '.plist' else b'sample\n')


def inventory(home):
    files = {}
    def failed(error):
        raise error
    for folder, dirs, names in os.walk(home, onerror=failed):
        for name in names + dirs:
            path = os.path.join(folder, name)
            try:
                s = os.lstat(path)
            except FileNotFoundError:
                continue
            files[os.path.relpath(path, home)] = (s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_ino)
    return files


def opening(line, home):
    # Wide fs_usage rows end with elapsed seconds, optional W and process.thread.
    if not re.search(r'\s(?:open\w*|creat|fopen|guarded_open\w*)\s', line):
        return None
    start = line.find(str(home)+'/')
    if start < 0:
        return None
    tail = line[start+len(str(home))+1:]
    fields = re.split(r'\s+\d+\.\d{6,}(?:\s+|$)', tail, maxsplit=1)
    if len(fields) != 2:
        return '', None
    process = re.fullmatch(r'(?:W\s+)?(.+)\.\d+', fields[1].strip())
    return fields[0].strip(), process[1].strip() if process else None


def opened(line, home):
    event = opening(line, home)
    return event[0] if event else None


class Trace:
    """Check both ends of the open trace with a known read. A partial trace cannot qualify an app."""
    def __init__(self, home):
        self.home = home
        self.paths = set()
        self.processes = {}
        self.bad = False

    def read(self):
        for line in self.process.stdout:
            if re.search('lost events|events lost|dropped events|buffer overrun', line, re.I):
                self.bad = True
            event = opening(line, self.home)
            if not event:
                continue
            path, process = event
            if path == '':
                self.bad = True
            elif path:
                self.paths.add(path)
                self.processes.setdefault(path,set()).add(process)

    def probe(self, name):
        end = time.monotonic()+3
        while self.process.poll() is None and time.monotonic() < end:
            with (self.home/name).open('rb'):
                pass
            time.sleep(.1)
            if name in self.paths:
                return True
        return False

    def __enter__(self):
        self.process = subprocess.Popen(
            ['sudo', '-n', '/usr/bin/fs_usage', '-w', '-f', 'filesys', '-t', '160'],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
        self.thread = threading.Thread(target=self.read, daemon=True)
        self.thread.start()
        self.started = self.probe('.apart-start.plist')
        return self

    def __exit__(self, *args):
        self.traced = self.started and self.probe('.apart-end.plist')
        if self.process.poll() is None:
            self.process.send_signal(signal.SIGINT)
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait(timeout=5)
        self.thread.join(timeout=3)
        self.traced &= not self.bad and not self.thread.is_alive()
        self.paths.difference_update(('.apart-start.plist', '.apart-end.plist'))


# Background reads of seeded files by macOS do not establish app access.
SERVICES = {
    'mds':'Spotlight indexing', 'mds_stores':'Spotlight indexing',
    'mdworker':'Spotlight indexing', 'mdworker_shared':'Spotlight indexing',
    'lsd':'Launch Services registration', 'cfprefsd':'preferences service',
    'sharedfilelistd':'recent documents service', 'pkd':'plug-in registration',
}


def executables(bundle):
    """Short-lived helpers may have exited before either process census."""
    names = set()
    if bundle.is_symlink():
        raise ValueError('Indirect app bundle')
    def failed(error):
        raise error
    for parent, _, files in os.walk(bundle, onerror=failed):
        for name in files:
            mode = (Path(parent)/name).lstat().st_mode
            if stat.S_ISREG(mode) and mode & 0o111:
                names.add(name)
    return names


def inspect(app, home, roots, text):
    copies = Path(lib.RUN, 'copies')
    kept = homes.Kept(home, copies/f'{app}-{len(list(copies.glob(app+"-*")))}')  # a second look gets its own folder
    before = inventory(home)
    with Trace(home) as trace:
        try:
            row = rounds.launch(app, 'small', 'word', 0, 'picture', text, audit=True)
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            row = dict(outcome=type(e).__name__)
        time.sleep(1)
        # Once more with the data folder it just made, as in every later round.
        try:
            second = rounds.launch(app, 'small', 'word', 0, 'picture', text, audit=True)
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            second = dict(outcome=type(e).__name__)
        time.sleep(1)
    after = inventory(home)
    # The same step as on a Mac in use, here against the real system services. Look again after a while.
    put_back, left = kept.restore(guard=lib.require_runner)
    time.sleep(10)
    late = kept.wrong()
    paths = trace.paths
    programs = executables(Path(lib.bundle(app))) | set(row.get('programs', [])) | set(second.get('programs', []))
    # fs_usage may truncate the executable name, including in the middle of a helper's name.
    by_app, unproven, services = set(), set(), {}
    for path in paths:
        for process in trace.processes[path]:
            if process and any(program.startswith(process) for program in programs):
                by_app.add(path)
            elif process in SERVICES:
                services[process] = SERVICES[process]
            else:
                unproven.add(path)
    for path in row.pop('outside', []) + second.pop('outside', []):
        if path.startswith(str(home)+'/'):
            name = os.path.relpath(path, home)
            paths.add(name)
            by_app.add(name)  # File descriptors came from the measured process tree.
    changes = {k: 'new' if k not in before else 'removed' if k not in after else 'changed'
               for k in before.keys() | after.keys() if before.get(k) != after.get(k)}

    def data(path):
        if any(path == p or path.startswith(p+'/') for p in roots):
            return True
        # Also catch new locations such as ByHost preferences, extension
        # containers, helper caches or crash logs outside the seeded paths.
        if not path.startswith('Library/'):
            return False
        return bool(re.search(r'obsidian|markedit|simplemd|macdown|marktext|zettlr|vscode|'
                              r'visual studio code|(?:^|[/. ])zed(?:$|[/. ])', path, re.I))

    picture = Path(lib.RUN, 'pictures', app+'-small.png')
    if row.get('covered'):
        row['outcome'] = 'covered window'
    return dict(row, second_start=second['outcome'], put_back=put_back, not_put_back=left, changed_later=late, traced=trace.traced, picture=picture.is_file(), opened=sorted(paths),
                services=services, processes={p:sorted(who or '' for who in trace.processes[p]) for p in sorted(trace.processes) if p in paths},
                opened_by_app=sorted(by_app), unproven=sorted(unproven),
                opened_data=sorted(x for x in by_app if data(x)), home_changes=changes,
                changed=sorted(x for x in changes if data(x)))


def pack(app, info, dest):
    bundle = Path(lib.bundle(app))
    archive = dest/(app+'.tar')
    subprocess.run(['/usr/bin/tar', '--mac-metadata', '--xattrs', '-cf', archive,
                    '-C', bundle.parent, bundle.name], check=True, timeout=120)
    info['tar_sha256'] = prepare.verify(archive)
    return archive


def fresh(dest):
    """For the rehearsal: the same archives, but no app is opened, so the home folder stays as clean as a person's.
    The answers of the home folder check are made up here. They never leave this hosted Mac."""
    lib.require_runner()
    dest.mkdir()
    prepare.compile_measure()
    apps = prepare.prepare_all()
    for app, info in apps.items():
        if 'error' not in info and app not in lib.VIEWS:
            pack(app, info, dest)
    passed = dict(outcome='ok', second_start='ok', traced=True, picture=True, changed=[], opened_data=[], opened_by_app=[], unproven=[])
    local.save(dest/'apart.json', dict(recipe=local.recipe(), commit=os.environ['GITHUB_SHA'], apps=apps,
                                       checks={a: dict(outcome=i['error']) if 'error' in i else passed for a, i in apps.items()}))


def main():
    lib.require_runner()
    lib.KEEP = True
    home = Path.home()
    if home != Path('/Users/runner'):
        raise SystemExit('Expected the disposable hosted home')
    dest = Path(lib.RUN, 'apart')
    dest.mkdir()
    prepare.compile_measure()
    apps = prepare.prepare_all()
    checks = {}
    output = dict(recipe=local.recipe(), commit=os.environ['GITHUB_SHA'], apps=apps, checks=checks)
    local.save(dest/'apart.json', output)
    for app, info in apps.items():
        if 'error' in info or app in lib.VIEWS:
            continue
        seal(pack(app, info, dest))
        local.save(dest/'apart.json', output)
    roots = data_paths(apps)
    seed(home, roots | {'.apart-start.plist', '.apart-end.plist'})
    text = lib.notes()['small']
    for app, info in apps.items():
        if 'error' in info:
            checks[app] = dict(outcome=info['error'])
        else:
            lib.PROGRAM[app] = info['executable']
            for _ in range(3):  # The trace loses events while the system indexes the home folder. Look again.
                try:
                    checks[app] = inspect(app, home, roots, text)
                except (OSError, ValueError, subprocess.SubprocessError) as e:
                    checks[app] = dict(outcome=type(e).__name__)
                if checks[app].get('traced') is not False:
                    break
                print(app, 'the trace lost events', flush=True)
        result = checks[app]
        print(app, result['outcome'], 'second start', result.get('second_start'), 'trace', result.get('traced', False),
              'profile changes', len(result.get('changed', [])), 'put back', len(result.get('put_back', [])),
              'not put back', len(result.get('not_put_back', []) + result.get('changed_later', [])), flush=True)
        local.save(dest/'apart.json', output)


if __name__ == '__main__':
    fresh(Path(sys.argv[2])) if sys.argv[1:2] == ['--fresh'] else main()
