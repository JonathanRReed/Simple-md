"""The film's plant diary, measured separately from the scorecard notes."""
import hashlib
import os
from pathlib import Path
import plistlib
import random
import subprocess

import homes
import lib
import outcomes
import prepare
import rounds

GENERATOR = Path.home()/'.t3/projects/simplemd-film/app/notes/today/five-mb'
COPY = Path.home()/'.t3/projects/simple-md-blood/compare-3/copy/SimpleMD.app'
NAME = 'SimpleMD Compare.app'
IDENT = 'com.jonathanrreed.simplemd-compare'
APPS = ('compare', 'ours')
STANDINS = ('standin-text', 'standin-leaf')
WORD = 'Today'


def read(path, expected=None):
    raw = path.read_bytes()
    if len(raw) != 5_000_000 or not raw.startswith(b'# Today\n'):
        raise ValueError('Expected the 5,000,000 byte diary headed Today')
    digest = hashlib.sha256(raw).hexdigest()
    if expected and digest != expected:
        raise ValueError('Diary changed since preparation')
    return raw.decode('utf-8'), digest


def check_copy(path):
    # This is the film's already renamed, ad hoc signed copy. The Electron
    # executable name and SMD_USER_DATA together select the isolated profile.
    contents = path/'Contents'
    exe = contents/'MacOS/Electron'
    if exe.resolve() != exe or not exe.is_file() or (contents/'PlugIns').exists():
        raise ValueError('Expected a direct comparison copy without plug-ins')
    info = plistlib.loads((contents/'Info.plist').read_bytes())
    handlers = ('CFBundleDocumentTypes', 'CFBundleURLTypes', 'UTImportedTypeDeclarations',
                'UTExportedTypeDeclarations', 'NSUserActivityTypes', 'NSServices', 'SUFeedURL')
    if (info.get('CFBundleIdentifier') != IDENT or info.get('CFBundleExecutable') != 'Electron'
            or info.get('CFBundleShortVersionString') != '0.5.0' or any(k in info for k in handlers)):
        raise ValueError('Wrong SimpleMD comparison copy')


def checked(path):
    check_copy(path)
    info = prepare.check_bundle('compare', path, '0.5.0')
    # Pin both the renamed launcher and the application code used in the film.
    exe = prepare.verify(path/'Contents/MacOS/Electron',
                         'a179bc3ffc9e5ad444b4b20b0e5bce5dbcab69f1a489a38e9f83c6ae6dc55f23')
    asar = prepare.verify(path/'Contents/Resources/app.asar',
                          '6bc2408405bf80d39bcd53502acee4327f827921189fd3ddd93d7422ceca0000')
    return dict(info, name='SimpleMD', sha256=exe, asar_sha256=asar, source='isolated film copy')


def withdraw(directory, *, guard=None):
    path = directory/'compare'/NAME
    check_copy(path)
    homes.withdraw(path, root=directory, guard=guard)


def hosted():
    return (os.getenv('GITHUB_ACTIONS') == 'true' and os.getenv('RUNNER_OS') == 'macOS'
            and os.getenv('RUNNER_ENVIRONMENT') == 'github-hosted')


def configure():
    # Local inventory only. The hosted comparison still has its own release.
    lib.SOURCE['compare'] = NAME
    homes.IDS['compare'] = IDENT
    if hosted():
        lib.STAND['leaf'] = ('text', 250, 25)
        for key in STANDINS:
            lib.SOURCE[key] = key+'.app'
            homes.IDS[key] = lib.ID+'-'+key


def standins(directory):
    binary = directory/'standin'
    subprocess.run(['xcrun', 'clang', '-fobjc-arc', '-framework', 'Cocoa', '-framework', 'WebKit',
                    lib.HERE+'/standin.m', '-o', binary], check=True)
    apps = {}
    for app in STANDINS:
        path = Path(lib.bundle(app))
        (path/'Contents/MacOS').mkdir(parents=True)
        info = dict(CFBundleIdentifier=homes.IDS[app], CFBundleExecutable='standin',
                    CFBundleShortVersionString='1', CFBundleName=app, CFBundlePackageType='APPL', LSUIElement=True)
        (path/'Contents/Info.plist').write_bytes(plistlib.dumps(info))
        subprocess.run(['cp', binary, path/'Contents/MacOS/standin'], check=True)
        subprocess.run(['codesign', '-f', '-s', '-', path], check=True)
        apps[app] = prepare.check_bundle(app, path, '1')
    return apps


def prepare_set(directory, rehearsal=False):
    note = directory/'diary.md'
    if rehearsal:
        if not hosted():
            raise ValueError('Stand-ins require a hosted Mac')
        note.write_bytes((b'# Today\n\n' + b'Plant.\n'*720000)[:5_000_000])
        digest = read(note)[1]
        apps = standins(directory)
    else:
        subprocess.run([GENERATOR, note], check=True, timeout=30)
        digest = read(note)[1]
        dest = directory/'compare'/NAME
        dest.parent.mkdir()
        check_copy(COPY)
        subprocess.run(['ditto', COPY, dest], check=True, timeout=90)
        apps = {'compare': checked(dest)}
    return dict(sha256=digest, apps=apps, rehearsal=rehearsal)


def env(app):
    values = lib.env(app)
    if app == 'compare':
        h = lib.home(app)
        values.update(SMD_USER_DATA=h+'/data', XDG_CONFIG_HOME=h+'/.config')
    return values


def command(app, kind, typing=False):
    if app != 'compare':
        return lib.command(app, kind, typing)
    path = Path(lib.RUN)/'compare'/NAME
    check_copy(path)
    data = env(app)['SMD_USER_DATA']
    lib.write(data+'/config', 'auto-update = false\n')
    os.makedirs(env(app)['TMPDIR'], exist_ok=True)
    return [str(path/'Contents/MacOS/Electron'), '--user-data-dir='+data,
            '--use-mock-keychain', lib.note(app, kind)]


def launch(*args, word=WORD, **kwargs):
    # This process runs one launch at a time. Keep the hosted recipe and the
    # scorecard reader unchanged, including when an interruption unwinds it.
    previous = rounds.WORD, rounds.env, rounds.command
    try:
        rounds.WORD, rounds.env, rounds.command = word, env, command
        return rounds.launch(*args, **kwargs)
    finally:
        rounds.WORD, rounds.env, rounds.command = previous


def compare_copy(directory, saved):
    old = checked(directory/'compare'/NAME)
    if old != saved['apps']['compare']:
        raise ValueError('The comparison copy changed')
    return old


def selected(directory, saved, blood):
    if saved['rehearsal']:
        if not hosted() or set(saved['apps']) != set(STANDINS):
            raise ValueError('Expected the hosted stand-ins')
        for app, info in saved['apps'].items():
            if (info['identifier'] != homes.IDS[app] or info['executable'] != 'standin'
                    or info != prepare.check_bundle(app, Path(lib.bundle(app)), '1')):
                raise ValueError('Wrong stand-in')
        return saved['apps']
    return dict(compare=compare_copy(directory, saved), ours=blood)


def plan(seed, count, rehearsal=False):
    rng = random.Random(seed)
    pair = STANDINS if rehearsal else APPS
    # Randomize the order within each pair of rounds, so each view leads five times.
    for number in range(count+1):
        sequence = tuple(reversed(sequence)) if number and number%2 == 0 else rng.sample(pair, 2)
        for app in sequence:
            for mode in ('word', 'memory'):
                yield number, 'diary', app, mode


def complete(data, *, require_3s=None):
    return data.get('outcome') == 'ok' and all_runs(data, require_3s=require_3s)


def all_runs(data, *, require_3s=None):
    rehearsal = data.get('rehearsal', False)
    if (data.get('part') != 'diary' or data['rounds'] != 10 or data['complete_through'] != data['rounds']
            or set(data['apps']) != set(STANDINS if rehearsal else APPS)
            or data['missing']['diary']):
        return False
    cells = {('diary',mode,a):10 for a in data['apps'] if a not in data['left_out'] for mode in ('word','memory')}
    try:
        outcomes.validate_cells(data,cells,require_3s=require_3s)
    except (ValueError,KeyError):
        return False
    # The seed fixes the relative order even if a cell ends.
    actual = [outcomes.key(r) for r in data['runs']]
    seen = set(actual)
    return actual == [key for key in plan(data['seed'],10,rehearsal) if key in seen]
