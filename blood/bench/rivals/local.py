"""Measurements on an idle Mac. Only the hosted job can prepare disk images."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import plistlib
from statistics import median
import signal
import subprocess
import time

import diary
import homes
import lib
import prepare
import report as tables
import rounds

QUIET = Path.home()/'.t3/projects/simple-md-blood/compare-3/quiet'
KINDS = ('small', 'five')


def save(path, value):
    temporary = path.with_suffix('.new')
    temporary.write_text(json.dumps(value, indent=2)+'\n')
    temporary.replace(path)


def load(path):
    return json.loads(path.read_text())


def configure(directory):
    lib.RUN = prepare.RUN = rounds.RUN = str(directory)
    lib.COPIES['ours'] = directory/'ours'/lib.SOURCE['ours']
    lib.KEEP = True


def recipe():
    digest = hashlib.sha256()
    # Everything that decides how an app is started. The hosted check must have used the same.
    for name in ('lib.py', 'prepare.py', 'rounds.py', 'measure.m', 'moving.m',
                 'pictures.inc', 'typing.inc', 'scroll.inc'):
        digest.update((Path(lib.HERE)/name).read_bytes())
    return digest.hexdigest()


def unpack(directory, artifact, app, info):
    version, source, expected = prepare.SOURCES[app]
    if app in ('vscode', 'marktext'):
        return prepare.prepare(app)  # ZIP or an explicitly excluded unsigned release.
    if info.get('sha256') != expected or info.get('source') != source or not info.get('tar_sha256'):
        raise prepare.ArchiveError('no verified archive in the hosted job')
    archive = artifact/(app+'.tar')
    prepare.verify(archive, info['tar_sha256'])
    dest = directory/app
    dest.mkdir()
    subprocess.run(['/usr/bin/tar', '--mac-metadata', '--xattrs', '-xf', archive, '-C', dest],
                   check=True, timeout=120)
    checked = prepare.check_bundle(app, Path(lib.bundle(app)), version)
    if checked['identifier'] != info['identifier']:
        raise prepare.ArchiveError('unexpected bundle identifier')
    return dict(info, **checked)


def prepare_local(directory, artifact):
    report = load(artifact/'apart.json')
    if report['recipe'] != recipe():
        raise SystemExit('Run the home folder check with this version of the scripts')
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if any(directory.iterdir()):
        raise SystemExit('Choose an empty measurements folder')
    save(directory/'before.json', homes.state(Path.home()))
    prepare.compile_measure(local=True)

    def loader(app):
        info = report['apps'][app]
        if 'error' in info:
            raise prepare.ArchiveError(info['error'])
        if app == 'ours':
            return info
        return unpack(directory, artifact, app, info)

    apps = prepare.prepare_all(loader)
    # An app may add files of its own, and change the ones that go back after every launch. Nothing else.
    home = Path.home()
    back = homes.changeable(home)
    unsafe = {lib.VIEWS.get(a, a) for a, check in report['checks'].items()
              if any((home/n).exists() and n not in back for n in check.get('changed', []))}
    for app, info in apps.items():
        proof = report['checks'].get(app, {})
        if app == 'release':
            info['error'] = 'shares its settings with the installed app'
        elif lib.VIEWS.get(app, app) in unsafe:
            info.setdefault('error', 'changes files that would not be put back')
        elif proof.get('outcome') != 'ok' or proof.get('second_start') != 'ok' or not proof.get('traced') or not proof.get('picture') or 'changed' not in proof:
            info.setdefault('error', 'home folder or window check did not pass')
        if app in lib.VIEWS and 'error' in apps[lib.VIEWS[app]]:
            info.setdefault('error', 'base app did not pass preparation')
        if info.get('error'):
            print(app, info['error'])
    save(directory/'ready.json', dict(recipe=recipe(), commit=report['commit'], apps=apps))


class Pause(Exception):
    pass


def quiet(deadline):
    if time.monotonic() >= deadline:
        raise Pause('time limit')
    for limit in (.14, 2):  # A busy moment gets one longer try.
        try:
            result = subprocess.run([QUIET], stdout=subprocess.DEVNULL, timeout=limit)
            break
        except OSError:
            raise Pause('idle check unavailable')
        except subprocess.TimeoutExpired:
            pass
    else:
        raise Pause('idle check too slow')
    if result.returncode:
        raise Pause('Mac in use, locked or asleep')


def plan(apps, scroll, part='all'):
    """Every launch in its order. `open` leaves typing and scrolling out. `scroll` opens the big note once, then scrolls it."""
    for number in range(rounds.ROUNDS+1):
        for index, kind in enumerate(KINDS):
            offset = (number+index) % len(apps)
            for app in apps[offset:] + apps[:offset]:
                modes = ['word', 'memory']
                if part == 'scroll':
                    modes = [] if kind != 'five' else ['scroll'] if number else ['word', 'scroll']
                elif part == 'all' and kind == 'five':
                    modes.append('typing')
                    if scroll:
                        modes.append('scroll')
                for mode in modes:
                    yield number, kind, app, mode


def collect(data, measure, checkpoint):
    # Keep partial rounds as raw observations. Only a full round advances the cursor.
    runs = data['runs']
    seen = {(r['round'], r['kind'], r['app'], r['mode']) for r in runs}
    times = {(r['kind'], r['app']): r['word_ms'] for r in runs if r['mode'] == 'word' and r['outcome'] == 'ok'}
    is_diary = data.get('part') == 'diary'
    order = (diary.plan(data['seed'], rounds.ROUNDS, data.get('rehearsal', False)) if is_diary
             else plan(list(data['apps']), data['scroll'], data.get('part', 'all')))
    for key in order:
        number, kind, app, mode = key
        if key in seen or app in data['left_out'] or app in data['missing'][kind]:
            continue
        if mode in ('typing', 'scroll') and app in data['skipped'][mode]:
            continue
        row = measure(app, kind, mode, times.get((kind, app), 0))
        # A notification can take the focus for a moment. Try the letters twice more, and keep what failed.
        for _ in range(2):
            if mode != 'typing' or row['outcome'] in ('ok', 'dialog'):
                break
            data.setdefault('failed_tries', []).append(dict(row, round=number, app=app))
            row = measure(app, kind, mode, times.get((kind, app), 0))
        row.update(round=number, app=app, kind=kind, mode=mode)
        runs.append(row)
        if row['outcome'] == 'dialog' or row.get('covered'):
            data['left_out'][app] = row.get('why', 'window covered or dialog')
        elif row['outcome'] != 'ok':
            skip = data['skipped'].get(mode, data['missing'][kind])
            skip[app] = row.get('why', row['outcome'])
        elif mode == 'word':
            times[kind, app] = row['word_ms']
        data['complete_through'] = number-1
        checkpoint()
        if is_diary and (data['left_out'] or data['missing'][kind]):
            return
    data['complete_through'] = rounds.ROUNDS


def summarize(data):
    result = {}
    if data['complete_through'] != rounds.ROUNDS:
        return result
    if data.get('part') == 'diary':
        if not diary.complete(data):
            return {}
        return {'diary': {a: tables.summary(data, 'diary', a) for a in data['apps']}}
    data['no_typing'] = data['skipped']['typing']
    data['typing_excluded'] = dict(data['no_typing'])
    for kind in KINDS:
        result[kind] = {}
        for app in data['apps']:
            # The scrolling set has one opening per app, only to know when the note stands.
            stats = {} if data.get('part') == 'scroll' else tables.summary(data, kind, app)
            result[kind][app] = stats
            if kind == 'five' and (stats or data.get('part') == 'scroll') and app not in data['left_out'] and data['scroll'] and app not in data['skipped']['scroll']:
                samples = [r for r in data['runs'] if r['app'] == app and r['mode'] == 'scroll'
                           and r['outcome'] == 'ok' and r['round']]
                if sorted(r['round'] for r in samples) != list(range(1, rounds.ROUNDS+1)):
                    raise ValueError('Incomplete scrolling rounds')
                for key in ('still_share', 'standstill_ms', 'empty_share'):
                    values = [r[key] for r in samples]
                    stats[key] = dict(median=median(values), min=min(values), max=max(values))
    return result


def running():
    """Another copy of one of the apps, started by the person at this Mac."""
    names = [f'/{lib.SOURCE[a]}/Contents/MacOS/' for a in homes.IDS if a not in ('ours', 'release')]
    paths = subprocess.check_output(['ps', '-axo', 'comm='], text=True, errors='replace').splitlines()
    return [n for n in names if any(n in p and not p.startswith(lib.RUN+'/') for p in paths)]


def run(directory, shipping, minutes, copies, only=(), previews=False, part='all'):
    deadline = time.monotonic() + minutes*60
    ready = load(directory/'ready.json')
    if ready['recipe'] != recipe():
        raise SystemExit('Scripts changed since preparation')
    result = directory/'local.json'
    before = load(directory/'before.json')
    after = directory/'after.json'
    if after.exists() and unexpected(before, load(after)):
        raise SystemExit('Review the home folder changes before resuming')
    if running():
        raise SystemExit('One of the apps is open')
    apps = ready['apps']
    if any('error' not in apps[a] for a in ('ours', 'ours-source')):
        path = Path(lib.bundle('ours'))
        supplied = prepare.check_bundle('ours', shipping, apps['ours']['version'])
        if supplied['identifier'] != homes.IDS['ours']:
            raise SystemExit('Unexpected shipping app')
        if not path.exists():
            path.parent.mkdir()
            subprocess.run(['ditto', shipping, path], check=True)
        exe = 'Contents/MacOS/'+supplied['executable']
        digest = prepare.verify(path/exe, prepare.verify(shipping/exe))
        for app in ('ours', 'ours-source'):
            apps[app].update(supplied, sha256=digest, source='shipping executable')
            if app == 'ours-source':
                apps[app]['name'] += ' (source)'
            for key in ('archive', 'download_bytes', 'tar_sha256'):
                apps[app].pop(key, None)
    for app, info in apps.items():
        if 'error' in info:
            continue
        path = Path(lib.bundle(app))
        checked = prepare.check_bundle(lib.VIEWS.get(app, app), path, info['version'])
        if checked['identifier'] != info['identifier'] or info['executable'] != checked['executable']:
            raise SystemExit('App changed since preparation')
        if app in lib.VIEWS or app == 'ours':
            continue
        if only and app not in only:
            info['error'] = 'measured in another group'
        elif not previews and list((path/'Contents/PlugIns').glob('*.appex')):
            info['error'] = 'brings its own Finder preview'
    for app, base in lib.VIEWS.items():
        if 'error' in apps[base]:
            apps[app].setdefault('error', apps[base]['error'])
    texts = lib.notes()
    machine = rounds.machine()
    data = load(result) if result.exists() else dict(
        apps=apps, machine=machine, commit=ready['commit'], reader='picture', kept_profiles=lib.KEEP, runs=[], left_out={},
        missing={k: {} for k in KINDS}, skipped={mode: {} if part in ('all', mode) else dict.fromkeys(apps, 'not part of this set')
                                              for mode in ('typing', 'scroll')}, scroll=part != 'open', part=part, rounds=rounds.ROUNDS,
        calibrations=[], complete_through=-1, started=datetime.now(timezone.utc).isoformat(),
        notes={k: hashlib.sha256(texts[k].encode()).hexdigest() for k in KINDS})
    if data.get('part', 'all') != part or data.get('rounds', 10) != rounds.ROUNDS:
        raise SystemExit('Another set was started here')
    if data['apps'] != apps or data['machine']['boot'] != machine['boot']:
        raise SystemExit('Different apps or Mac session')
    rounds.select_apps(data)
    if len(data['left_out']) == len(apps):
        save(result, data)
        raise SystemExit('No eligible apps')
    os.environ['LOCAL_MEASURE'] = 'quiet'
    kept = homes.Kept(Path.home(), copies/datetime.now().strftime('%b%d-%H%M%S'))
    if 'error' not in apps['macdown']:
        subprocess.run(['defaults', 'import', apps['macdown']['identifier'], '-'],
                       input=plistlib.dumps(lib.MACDOWN), check=True, timeout=30)
        data['attempted'] = sorted({*data.get('attempted', []), 'macdown'})  # clean() removes the settings again
    signal.signal(signal.SIGTERM, lambda *_: signal.raise_signal(signal.SIGINT))

    def measure(app, kind, mode, after):
        try:
            quiet(deadline)
            if app != 'control':
                data['attempted'] = sorted(set(data.get('attempted', [])) | {lib.VIEWS.get(app, app)})
                save(result, data)
            look = app != 'control' and mode == 'word' and not any(
                r['app'] == app and r['kind'] == kind and r['mode'] == mode for r in data['runs'])
            row = rounds.launch(app, kind, mode, after, 'picture', texts[kind],
                                guard=lambda: quiet(deadline), audit=look)
            private = homes.private_files(row.pop('outside', []), Path.home(), directory)
            if private:  # Never print or store the names.
                row = dict(outcome='dialog', why=f'opened {len(private)} files of this Mac')
            return row
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            return dict(outcome='measurement failed', why=type(e).__name__)
        finally:
            touched, left = kept.restore()
            for name in touched:
                data.setdefault('put_back', {}).setdefault(app, {}).setdefault(name, 0)
                data['put_back'][app][name] += 1
            if left:
                data['not_put_back'] = left
                save(result, data)
                raise SystemExit('Could not put back '+', '.join(left))

    try:
        quiet(deadline)
        if subprocess.check_output([directory/'measure', '--reader'], text=True).strip() != 'picture':
            raise Pause('window capture unavailable')
        if data['complete_through'] == rounds.ROUNDS:
            return
        if data['scroll']:
            control = measure('control', 'small', 'calibrate', 0)
            data['calibrations'].append(control)
            if control['outcome'] != 'ok' or control.get('still_share', 1) >= .02:
                data['scroll'] = False
                data['skipped']['scroll'] = dict.fromkeys(apps, 'recorder check failed')
            save(result, data)
        collect(data, measure, lambda: save(result, data))
        data['summary'] = summarize(data)
    except Pause as e:
        print('Paused,', e)
    finally:
        save(result, data)
        for app in data.get('attempted', []):
            homes.withdraw(Path(lib.bundle(app)))
        # The service behind the recent lists may write once more after the last app is gone.
        time.sleep(3)
        kept.restore()
        compare(directory, before)


def unexpected(before, after):
    """New files of the apps are removed at the end. Anything that was there before must be the same."""
    # The installed SimpleMD isn't started here, but its owner may use it between two pieces.
    # A Finder preview must be gone again after every piece.
    return [c for c in homes.differences(before, after)
            if c[1] != 'release' and (c[0] != 'new' or c[2].startswith('plugin '))]


def compare(directory, before):
    current = homes.state(Path.home())
    save(directory/'after.json', current)
    changes = list(homes.differences(before, current))
    for change in changes:
        print(*change)
    if not changes:
        print('Home folder state unchanged')


def clean(directory):
    before, after = load(directory/'before.json'), load(directory/'after.json')
    data = load(directory/'local.json')
    started = set(data.get('attempted', []))
    for app in homes.IDS:
        path = directory/app/lib.SOURCE[app]
        registered = 'registered '+str(path)
        added = registered in after[app] and registered not in before[app]
        if (added or app in started) and path.is_dir() and path.resolve() == path:
            homes.withdraw(path)
        if app in started:
            homes.forget_settings(Path.home(), app, before)
            homes.remove_new(Path.home(), app, before, after)
    compare(directory, before)


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('state', 'prepare', 'run', 'clean'):
        sub = commands.add_parser(name)
        sub.add_argument('path', type=Path, metavar='FILE' if name == 'state' else 'DIR')
        if name == 'prepare':
            sub.add_argument('--apart', type=Path, default=Path('apart'))
        if name == 'run':
            sub.add_argument('--minutes', type=int, required=True)
            sub.add_argument('--app', type=Path, required=True)
            sub.add_argument('--copies', type=Path, required=True)
            sub.add_argument('--only', nargs='+', default=[], choices=list(homes.IDS))
            sub.add_argument('--part', choices=('all', 'open', 'scroll'), default='all')
            sub.add_argument('--rounds', type=int, default=10, help='fewer only to rehearse')
            sub.add_argument('--previews', action='store_true', help='also start apps that bring a Finder preview')
    args = parser.parse_args()
    directory = args.path.resolve()
    configure(directory)
    if args.command == 'state':
        current = homes.state(Path.home())
        if directory.exists():
            for change in homes.differences(load(directory), current):
                print(*change)
        else:
            save(directory, current)
    elif args.command == 'prepare':
        prepare_local(directory, args.apart.resolve())
    elif args.command == 'clean':
        clean(directory)
    else:
        rounds.ROUNDS = tables.ROUNDS = args.rounds
        run(directory, args.app.resolve(), args.minutes, args.copies.resolve(), args.only, args.previews, args.part)


if __name__ == '__main__':
    main()
