"""Measurements on an idle Mac. Only the hosted job can prepare disk images."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import time

import diary
import homes
import lib
import outcomes
import prepare
import report as tables
import rounds
import steps
from steps import save

QUIET = Path.home()/'.t3/projects/simple-md-blood/compare-3/quiet'
KINDS = ('small', 'five')


def load(path):
    return json.loads(steps.read(path))


def configure(directory):
    directory = lib.direct_directory(directory)
    lib.RUN = prepare.RUN = rounds.RUN = str(directory)
    lib.COPIES['ours'] = directory/'ours'/lib.SOURCE['ours']
    lib.KEEP = True
    diary.configure()
    lib.prepared(directory)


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


def unsafe_proof(home, check, back):
    owners = homes.owner_roots(home, back)
    # A listing of the root itself does not establish that a file in it was read.
    if any(n.casefold().startswith(root.casefold()+'/') for n in check.get('opened_by_app', [])
           for root in owners):
        return True
    return any(homes.in_tree(n, owners) or ((home/n).exists() and n not in back and not homes.in_tree(n, homes.LEFT))
               for n in check.get('changed', []))


def prepare_local(directory, artifact, rehearsal=False):
    lib.prepared(directory)
    report = load(artifact/'apart.json')
    if report['recipe'] != recipe():
        raise SystemExit('Run the home folder check with this version of the scripts')
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if any(directory.iterdir()):
        raise SystemExit('Choose an empty measurements folder')
    save(directory/'before.json', homes.state(Path.home()))
    film = diary.prepare_set(directory, rehearsal)
    prepare.compile_measure(local=True)

    def loader(app):
        info = report['apps'][app]
        if 'error' in info:
            raise prepare.ArchiveError(info['error'])
        if app in ('ours', 'release'):
            return info  # Never unpack the ordinary release on this Mac.
        return unpack(directory, artifact, app, info)

    apps = prepare.prepare_all(loader)
    # An app may add files of its own, and change the ones that go back after every launch. Nothing else.
    home = Path.home()
    back = homes.changeable(home)
    unsafe = {lib.VIEWS.get(a, a) for a, check in report['checks'].items()
              if unsafe_proof(home, check, back)}
    for app, info in apps.items():
        proof = report['checks'].get(app, {})
        if app == 'release':
            info['error'] = 'shares its settings with the installed app'
        elif lib.VIEWS.get(app, app) in unsafe:
            info.setdefault('error', 'uses existing app data or changes files that would not be put back')
        elif proof.get('outcome') != 'ok' or proof.get('second_start') != 'ok' or not proof.get('traced') or not proof.get('picture') or 'changed' not in proof or 'opened_by_app' not in proof:
            info.setdefault('error', 'home folder or window check did not pass')
        if app in lib.VIEWS and 'error' in apps[lib.VIEWS[app]]:
            info.setdefault('error', 'base app did not pass preparation')
        if info.get('error'):
            print(app, info['error'])
    checks = {app:{k:proof.get(k,[]) for k in ('opened_by_app','opened_data','unproven','changed')}
              for app,proof in report['checks'].items()}
    save(directory/'ready.json', dict(recipe=recipe(), commit=report['commit'], apps=apps, diary=film, checks=checks,
                                     owners=sorted(homes.owner_roots(home, back))))


# macOS writes an app's recent list and settings up to a few seconds after the app is gone.
LATE = 8_000_000_000

class Pause(Exception):
    pass


def quiet(deadline):
    if time.monotonic() >= deadline:
        raise Pause('time limit')
    for limit in (.14, 2):  # A busy moment gets one longer try.
        try:
            result = subprocess.run([QUIET], stdout=subprocess.PIPE, timeout=limit)
            break
        except OSError:
            raise Pause('idle check unavailable')
        except subprocess.TimeoutExpired:
            pass
    else:
        raise Pause('idle check too slow')
    if result.returncode:
        raise Pause('Mac in use, locked or asleep')
    try:
        return float(result.stdout.split()[1])
    except (AttributeError, IndexError, TypeError, ValueError):
        raise Pause('Unreadable idle check')


class UnsafeCleanup(RuntimeError):
    pass


class QuietGuard:
    # One continuous idle period must cover every launch in the piece.
    # A later quiet check must never undo an earlier refusal.
    def __init__(self):
        self.wall = time.time_ns()
        self.mono = time.monotonic_ns()
        self.failure = None

    def refuse(self, reason):
        self.failure = str(reason)
        raise UnsafeCleanup(self.failure)

    def __call__(self):
        if self.failure:
            raise UnsafeCleanup(self.failure)
        try:
            idle = quiet(float('inf'))
        except Pause as error:
            self.refuse(error)
        elapsed = time.monotonic_ns()-self.mono
        if abs(time.time_ns()-self.wall-elapsed) > 2_000_000_000:
            self.refuse('Clock changed or Mac slept during measurements')
        if not idle >= elapsed/1e9 + 1:  # quiet prints whole seconds
            self.refuse('Input since the start of this piece')

    def interval(self,row):
        self()
        start, end = row['app_start_ns'], row['app_end_ns']
        runtime = row.get('app_runtime_ns')
        if (runtime is None or not self.wall <= start <= end <= time.time_ns() or
                abs((end-start)-runtime) > 2_000_000_000):
            self.refuse('Unverified launch duration or Mac slept')
        return [start,end+LATE]


def plan(apps, scroll, part='all', numbers=None, missing=None):
    """Every launch in its order. `open` leaves typing and scrolling out. `scroll` opens the big note once, then scrolls it."""
    for number in range(rounds.ROUNDS+1) if numbers is None else numbers:
        for index, kind in enumerate(KINDS):
            active = [a for a in apps if not missing or a not in missing[kind]]
            for app in rounds.order(active, number, index):
                modes = ['word', 'memory']
                if part == 'scroll':
                    modes = [] if kind != 'five' else ['scroll'] if number else ['word', 'scroll']
                elif part == 'all' and kind == 'five':
                    modes.append('typing')
                    if scroll:
                        modes.append('scroll')
                for mode in modes:
                    yield number, kind, app, mode


def drop_partial(data):
    """A round that was stopped doesn't count, for any app. It stays in the file, and is measured again from its start."""
    through = data.get('complete_through', -1)
    tries = data.get('failed_tries', [])
    stopped = [r for r in tries if r['round'] > through]
    if stopped:
        data.setdefault('stopped_tries', []).append(stopped)
        tries[:] = [r for r in tries if r['round'] <= through]
    partial = [r for r in data['runs'] if r['round'] > through]
    if not partial:
        return
    data.setdefault('stopped_rounds', []).append(partial)
    data['runs'][:] = [r for r in data['runs'] if r['round'] <= through]
    for r in partial:
        if outcomes.fault(r):
            outcomes.missing(data,r['kind'],r['mode']).pop(r['app'],None)
        elif r['outcome'] == 'dialog' or r.get('covered'):
            data['left_out'].pop(r['app'], None)
        elif r['outcome'] != 'ok':
            data['skipped'].get(r['mode'], data['missing'][r['kind']]).pop(r['app'], None)


def calibrate(data, measure, checkpoint):
    attempts = data['calibrations']
    data['calibrated'] = False
    for attempt in range(3):
        if attempt:
            time.sleep(20)
        control = measure('control', 'small', 'calibrate', 0)
        attempts.append(control)
        if (control['outcome'] == 'ok' and control.get('hz') == control.get('screen_hz') == 120
                and control.get('refreshes') == 600
                and control.get('still_share', 1) < .02
                and control.get('draw_misses', 600) + control.get('capture_misses', 600) < 12):
            data['calibrated'] = True
            checkpoint()
            return
        checkpoint()
    if data.get('complete_through', -1) > 0:
        return  # Keep counted rounds. The next piece starts with a fresh control.
    data['scroll'] = False
    data['skipped']['scroll'] = dict.fromkeys(data['apps'], 'recorder check failed')
    checkpoint()


def collect(data, measure, checkpoint):
    drop_partial(data)
    runs = data['runs']
    seen = {(r['round'], r['kind'], r['app'], r['mode']) for r in runs}
    times = {(r['kind'], r['app']): r['word_ms'] for r in runs if r['mode'] == 'word' and r['outcome'] == 'ok'}
    is_diary = data.get('part') == 'diary'

    def schedule(numbers):
        apps = [a for a in data['apps'] if a not in data['left_out']
                and (data.get('part') != 'scroll' or a not in data['skipped']['scroll'])]
        return plan(apps, data['scroll'], data.get('part', 'all'), numbers, data['missing'])

    if is_diary:
        if 'order' not in data:
            data['order'] = [list(key) for key in diary.plan(data['seed'], rounds.ROUNDS, data.get('rehearsal', False))]
            checkpoint()
        order = data['order']
    else:
        order = rounds.schedule(data, schedule, checkpoint)
    if data['scroll'] and 'calibrations' in data:
        calibrate(data, measure, checkpoint)
        if data['scroll'] and not data['calibrated']:
            return
    if not data['scroll'] and data.get('part') == 'scroll':
        data['complete_through'] = rounds.ROUNDS
        checkpoint()
        return
    for index, key in enumerate(map(tuple, order)):
        number, kind, app, mode = key
        last = index+1 == len(data['order']) or data['order'][index+1][0] != number
        if (key in seen or app in outcomes.missing(data,kind,mode) or app in data['left_out'] or app in data['missing'][kind]
                or (mode in ('typing', 'scroll') and app in data['skipped'][mode])):
            if last and number > data.get('complete_through', -1):
                data['complete_through'] = number
                checkpoint()
            continue
        for attempt in range(3):
            row = measure(app, kind, mode, times.get((kind, app), 0))
            row.update(round=number, app=app, kind=kind, mode=mode)
            failure = outcomes.fault(row)
            if failure and (outcomes.measured(row) or row.get('covered')):
                row.update(close_fault=failure, outcome='covered window' if row.get('covered') else 'ok')
                failure = None
            # Keep the existing typing retries for a momentary loss of focus.
            retry_typing = mode == 'typing' and row['outcome'] not in ('ok','dialog') and attempt < 2
            if not failure and not retry_typing:
                break
            data.setdefault('failed_tries', []).append(dict(row))
            if attempt < 2:
                checkpoint()
        runs.append(row)
        if failure:
            missing = data.setdefault('tool_failures',{}).setdefault(kind,{}).setdefault(mode,{})
            missing[app] = outcomes.PREFIX+failure
        elif row['outcome'] == 'dialog' or row.get('covered'):
            data['left_out'][app] = row.get('why', 'window covered or dialog')
        elif row['outcome'] != 'ok':
            skip = data['skipped'].get(mode, data['missing'][kind])
            skip[app] = row.get('why', row['outcome'])
        elif mode == 'word':
            times[kind, app] = row['word_ms']
        data['complete_through'] = number if last else number-1
        checkpoint()
        if is_diary and (data['missing'][kind] or data['left_out']):
            return
    data['complete_through'] = rounds.ROUNDS
    if not is_diary:
        data['positions'] = rounds.positions(data)
        checkpoint()
    if is_diary and diary.all_runs(data):
        data['outcome'] = 'ok'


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
            if kind == 'five' and (stats or data.get('part') == 'scroll') and app not in data['left_out'] and data['scroll'] and app not in data['skipped']['scroll'] and app not in data['missing'][kind] and app not in outcomes.missing(data,kind,'scroll'):
                samples = [r for r in data['runs'] if r['app'] == app and r['mode'] == 'scroll'
                           and r['outcome'] == 'ok' and r['round']]
                if sorted(r['round'] for r in samples) != list(range(1, rounds.ROUNDS+1)):
                    raise ValueError('Incomplete scrolling rounds')
                for key in ('still_share', 'standstill_ms', 'empty_share'):
                    values = [r[key] for r in samples]
                    stats[key] = tables.spread(values)
    return result


def running(apps=None):
    """Another copy of one of the apps, started by the person at this Mac."""
    names = [f'/{lib.SOURCE[a]}/Contents/MacOS/' for a in apps or [a for a in homes.IDS if a not in ('ours', 'release')]]
    paths = subprocess.check_output(['ps', '-axo', 'comm='], text=True, errors='replace').splitlines()
    return [n for n in names if any(n in p and not p.startswith(lib.RUN+'/') for p in paths)]


def run(directory, shipping, minutes, copies, only=(), previews=False, part='all'):
    lib.prepared(directory)
    deadline = time.monotonic() + minutes*60
    ready = load(directory/'ready.json')
    if ready['recipe'] != recipe():
        raise SystemExit('Scripts changed since preparation')
    result = directory/'local.json'
    if (directory/'piece-active').exists():
        raise SystemExit('Previous piece did not finish cleanup. Review the home folder changes.')
    if running():
        raise SystemExit('One of the apps is open')
    apps = ready['apps']
    is_diary = part == 'diary'
    if is_diary:
        if rounds.ROUNDS != 10:
            raise SystemExit('The diary needs ten rounds')
        film = ready['diary']
        text, diary_digest = diary.read(directory/'diary.md', film['sha256'])
        owner = homes.simplemd_trees(Path.home())
    if not (is_diary and film['rehearsal']) and any('error' not in apps[a] for a in ('ours', 'ours-source')):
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
    if is_diary:
        apps = diary.selected(directory, film, apps.get('ours'))
        if not film['rehearsal'] and 'error' not in apps['ours']:
            checked = prepare.check_bundle('ours', Path(lib.bundle('ours')), apps['ours']['version'])
            if checked['identifier'] != homes.IDS['ours'] or checked['executable'] != apps['ours']['executable']:
                raise SystemExit('Unexpected Blood copy')
        texts = {'diary': text}
        kinds = ('diary',)
    else:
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
        kinds = KINDS
    machine = rounds.machine()
    data = load(result) if result.exists() else dict(
        apps=apps, machine=machine, commit=ready['commit'], reader='picture', kept_profiles=lib.KEEP, runs=[], left_out={},
        missing={k: {} for k in kinds}, skipped={mode: {} if part in ('all', mode) else dict.fromkeys(apps, 'not part of this set')
                                              for mode in ('typing', 'scroll')}, scroll=part not in ('open', 'diary'), part=part, rounds=rounds.ROUNDS,
        calibrations=[], complete_through=-1, started=datetime.now(timezone.utc).isoformat(),
        notes={k: hashlib.sha256(texts[k].encode()).hexdigest() for k in kinds})
    if data['commit'] != ready['commit'] or data.get('part', 'all') != part or data.get('rounds', 10) != rounds.ROUNDS:
        raise SystemExit('Another set was started here')
    if data['apps'] != apps or data['machine']['boot'] != machine['boot']:
        raise SystemExit('Different apps or Mac session')
    if is_diary:
        if not result.exists():
            data.update(seed=secrets.randbits(64), rehearsal=film['rehearsal'], outcome='not complete')
        if data['notes'] != {'diary': diary_digest} or data['rehearsal'] != film['rehearsal']:
            raise SystemExit('Diary changed since this set started')
        if not set(data.get('attempted', [])).issubset(apps):
            raise SystemExit('Unexpected app in the diary set')
    drop_partial(data)
    rounds.select_apps(data)
    if len(data['left_out']) == len(apps):
        save(result, data)
        raise SystemExit('No eligible apps')
    os.environ['LOCAL_MEASURE'] = 'quiet'
    home = Path.home()
    containers = {app: homes.protected(home,app,path) for app in homes.IDS
                  if app != 'release' and (path := Path(lib.bundle(app))).is_dir()}
    previous = directory/'after.json'
    old = load(previous if previous.exists() else directory/'before.json')
    before = homes.state(home)
    for change in homes.differences(old, before):
        print('Between pieces, retained', *change)
    save(directory/'before.json', before)
    kept = homes.Kept(home, copies/datetime.now().strftime('%b%d-%H%M%S-%f'))
    launches = {}
    guard = QuietGuard()
    data.setdefault('pieces', []).append(dict(launches=launches, containers=containers))
    active = directory/'piece-active'
    active.touch(exist_ok=False)
    signal.signal(signal.SIGTERM, lambda *_: signal.raise_signal(signal.SIGINT))

    def measure(app, kind, mode, after):
        base = lib.VIEWS.get(app, app)
        interval = ()

        def record(row):
            nonlocal interval
            if base in homes.IDS and 'app_start_ns' in row and 'app_end_ns' in row:
                interval = guard.interval(row)
                launches.setdefault(base, []).append(interval)
                data['attempted'] = sorted(set(data.get('attempted', [])) | {base})

        try:
            quiet(deadline)
            if launches:
                left = kept.retry(launches,guard)
                if left:
                    raise UnsafeCleanup('Review service files ' + ' '.join(left))
            look = app != 'control' and mode == 'word' and not any(
                r['app'] == app and r['kind'] == kind and r['mode'] == mode for r in data['runs'])
            launch = diary.launch if is_diary else rounds.launch
            row = launch(app, kind, mode, after, 'picture', texts[kind],
                         guard=lambda: quiet(deadline), audit=look, on_exit=record)
            private = homes.private_files(row.pop('outside', []), home, directory, ready['owners'])
            if private:  # Never print or store the names.
                row = dict(outcome='dialog', why=f'opened {len(private)} files of this Mac')
            return row
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            return dict(outcome='measurement failed', why=type(e).__name__)
        finally:
            touched, left = kept.restore(app=base, interval=interval, guard=guard)
            for name in touched:
                data.setdefault('put_back', {}).setdefault(app, {}).setdefault(name, 0)
                data['put_back'][app][name] += 1
            if left:
                print('Pending service files', *left)

    try:
        quiet(deadline)
        if subprocess.check_output([directory/'measure', '--reader'], text=True).strip() != 'picture':
            raise Pause('window capture unavailable')
        if is_diary and (data['missing']['diary'] or data['left_out']):
            raise SystemExit('Diary set not complete')
        if data['complete_through'] == rounds.ROUNDS:
            if is_diary and not diary.complete(data):
                raise SystemExit('Diary set not complete')
            return
        collect(data, measure, lambda: save(result, data))
        data['summary'] = summarize(data)
        if is_diary and not data['summary']:
            raise SystemExit('Diary set not complete')
    except Pause as e:
        if launches and str(e) != 'time limit':
            guard.failure = str(e)
        print('Paused,', e)
    finally:
        save(result, data)
        try:
            if guard.failure:
                raise UnsafeCleanup(guard.failure)
            for app in launches:
                if 'registered '+str(lib.bundle(app)) in before.get(app, {}):
                    continue
                if app == 'compare':
                    diary.withdraw(directory,guard=guard)
                else:
                    homes.withdraw(Path(lib.bundle(app)),guard=guard)
            time.sleep(3)
            kept.retry(launches,guard)
            after = homes.state(home)
            homes.clean_piece(home, before, after, launches, guard=guard)
        except UnsafeCleanup as error:
            print('Cleanup refused', error)
        current = compare(directory, before)
        wrong = homes.unexplained(home,before,current,launches,containers)
        foreign = is_diary and not running(['release']) and homes.simplemd_trees(home) != owner
        left = kept.wrong()
        if left:
            data['not_put_back'] = left
            print('Could not put back', *left)
        if wrong or foreign or left or guard.failure:
            data.update(outcome='not complete', summary={})
            save(result, data)
            raise SystemExit('Review the home folder changes. Cleanup stopped. ' + ' '.join(left))
        active.unlink()


def unexpected(before, after, launches=None):
    return homes.unexplained(Path.home(),before,after,launches or {})


def compare(directory, before):
    current = homes.state(Path.home())
    save(directory/'after.json', current)
    changes = list(homes.differences(before, current))
    for change in changes:
        print(*change)
    if not changes:
        print('Home folder state unchanged')
    return current


def clean(directory):
    # All mutations happen during the piece. A later invocation has no
    # authority to delete a file or reset a preferences domain.
    if (directory/'piece-active').exists():
        raise SystemExit('Cleanup did not complete')
    data = load(directory/'local.json')
    before, after = load(directory/'before.json'), load(directory/'after.json')
    piece = data.get('pieces', [{}])[-1]
    if homes.unexplained(Path.home(), before, after, piece.get('launches',{}),piece.get('containers')):
        raise SystemExit('Review the home folder changes')


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('state', 'prepare', 'run', 'clean'):
        sub = commands.add_parser(name)
        sub.add_argument('path', type=Path, metavar='FILE' if name == 'state' else 'DIR')
        if name == 'prepare':
            sub.add_argument('--diary-standins', action='store_true')
            sub.add_argument('--apart', type=Path, default=Path('apart'))
        if name == 'run':
            sub.add_argument('--minutes', type=int, required=True)
            sub.add_argument('--app', type=Path, required=True)
            sub.add_argument('--copies', type=Path, required=True)
            sub.add_argument('--only', nargs='+', default=[], choices=list(homes.IDS))
            sub.add_argument('--part', choices=('all', 'open', 'scroll', 'diary'), default='all')
            sub.add_argument('--rounds', type=int, default=10, help='fewer only to rehearse')
            sub.add_argument('--previews', action='store_true', help='also start apps that bring a Finder preview')
    args = parser.parse_args()
    directory = args.path.absolute()
    if args.command != 'state':
        directory = lib.direct_directory(directory).resolve()  # Only after validating the supplied path.
        configure(directory)
    if args.command == 'state':
        current = homes.state(Path.home())
        if directory.exists():
            for change in homes.differences(load(directory), current):
                print(*change)
        else:
            save(directory, current)
    elif args.command == 'prepare':
        prepare_local(directory, args.apart.resolve(), args.diary_standins)
    elif args.command == 'clean':
        clean(directory)
    else:
        rounds.ROUNDS = tables.ROUNDS = args.rounds
        run(directory, args.app.resolve(), args.minutes, args.copies.resolve(), args.only, args.previews, args.part)


if __name__ == '__main__':
    main()
