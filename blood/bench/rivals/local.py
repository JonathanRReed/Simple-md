"""Measurements on an idle Mac. Only the hosted job can prepare disk images."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from itertools import zip_longest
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
    # The owner allows an app to read its own preferences file, including
    # md.obsidian.plist, with a copy made beforehand and restored afterwards.
    owners = homes.owner_roots(home, back)
    # A listing of the root itself does not establish that a file in it was read.
    if any(n.rstrip('/').casefold().startswith(root.casefold()+'/')
           for field in ('opened_by_app','unproven') for n in check.get(field, [])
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
    checks = {app:{k:proof.get(k,[]) for k in ('opened_by_app','opened_data','unproven','changed','services')}
              for app,proof in report['checks'].items()}
    save(directory/'ready.json', dict(recipe=recipe(), commit=report['commit'], apps=apps, diary=film, checks=checks,
                                     owners=sorted(homes.owner_roots(home, back)), both_memory=True))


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
        self.safe_until = self.wall

    def poll(self, deadline):
        if self.failure:
            raise UnsafeCleanup(self.failure)
        now = time.time_ns()
        try:
            idle = quiet(deadline)
        except Pause as error:
            if str(error) != 'time limit':
                self.failure = str(error)
            raise
        elapsed = time.monotonic_ns()-self.mono
        if abs(time.time_ns()-self.wall-elapsed) > 2_000_000_000:
            self.refuse('Clock changed or Mac slept during measurements')
        if not idle >= elapsed/1e9 + 1:  # quiet prints whole seconds
            self.refuse('Input since the start of this piece')
        self.safe_until = now
        return idle

    def refuse(self, reason):
        self.failure = str(reason)
        raise UnsafeCleanup(self.failure)

    def __call__(self):
        try:
            self.poll(float('inf'))
        except Pause as error:
            self.refuse(error)

    def interval(self,row):
        self()
        return self.span(row)

    def span(self,row):
        start, end = row['app_start_ns'], row['app_end_ns']
        runtime = row.get('app_runtime_ns')
        if (runtime is None or not self.wall <= start <= end <= time.time_ns() or
                abs((end-start)-runtime) > 2_000_000_000):
            self.refuse('Unverified launch duration or Mac slept')
        return [start,end+LATE]


def plan(apps, scroll, part='all', numbers=None, missing=None, data=None):
    """Balance each measurement separately. Identical groups keep adjacent starts."""
    for number in range(rounds.ROUNDS+1) if numbers is None else numbers:
        for index, kind in enumerate(KINDS):
            modes = ['word','memory']
            if part=='scroll':
                modes = [] if kind!='five' else ['scroll'] if number else ['word','scroll']
            elif part=='all' and kind=='five':
                modes += ['typing','scroll'] if scroll else ['typing']
            groups = []
            for mode in modes:
                active = [a for a in apps
                          if (a != 'compare' or (part != 'scroll' and kind == 'five' and mode in ('word', 'memory')))
                          and (not missing or a not in missing[kind])
                          and not outcomes.stopped(data or {},kind,mode,a)]
                groups.append(rounds.order(active,number,index))
            for turn in zip_longest(*groups):
                for mode,app in zip(modes,turn):
                    if app is not None:
                        yield number,kind,app,mode


def drop_partial(data):
    """A round that was stopped doesn't count, for any app. It stays in the file, and is measured again from its start."""
    through = data.get('complete_through', -1)
    tries = data.get('failed_tries', [])
    stopped = [r for r in tries if r['round'] > through]
    if stopped:
        data.setdefault('stopped_tries', []).append(stopped)
        tries[:] = [r for r in tries if r['round'] <= through]
    if 'endings' in data:
        data['endings'][:] = [e for e in data['endings'] if e['round']<=through or e['safety']]
    partial = [r for r in data['runs'] if r['round'] > through]
    if not partial:
        return
    data.setdefault('stopped_rounds', []).append(partial)
    data['runs'][:] = [r for r in data['runs'] if r['round'] <= through]
    for r in partial:
        if outcomes.fault(r):
            outcomes.missing(data,r['kind'],r['mode']).pop(r['app'],None)
        elif outcomes.ending(r):
            data.get('left_out',{}).pop(r['app'], None)
            data['skipped'].get(r['mode'], data['missing'][r['kind']]).pop(r['app'], None)


def calibrate(data, measure, checkpoint):
    attempts = data['calibrations']
    data['calibrated'] = False
    call = attempts[-1].get('call',0)+1 if attempts else 1
    for attempt in range(3):
        if attempt:
            time.sleep(20)
        control = measure('control', 'small', 'calibrate', 0)
        if control['outcome'] in ('input','not quiet'):
            raise Pause('Mac in use, locked or asleep')
        attempts.append(dict(control,call=call,attempt=attempt+1))
        if outcomes.calibrated(control):
            data['calibrated'] = True
            checkpoint()
            return
        checkpoint()
    if data.get('part')=='scroll' and not outcomes.recorder_failed(attempts):
        return  # Keep counted rounds until three separate pieces fail their controls.
    data['scroll'] = False
    data['skipped']['scroll'] = dict.fromkeys(data['apps'], 'recorder check failed')
    checkpoint()


def collect(data, measure, checkpoint):
    drop_partial(data)
    data.setdefault('endings',[])
    runs = data['runs']
    seen = {(r['round'], r['kind'], r['app'], r['mode']) for r in runs}
    times = {(r['kind'], r['app']): r['word_ms'] for r in runs if r['mode'] == 'word' and not outcomes.ending(r)}
    is_diary = data.get('part') == 'diary'

    def schedule(numbers):
        apps = [a for a in data['apps'] if a not in data['left_out']]
        if is_diary:
            return (key for key in diary.plan(data['seed'],rounds.ROUNDS,data.get('rehearsal',False))
                    if key[0] in numbers and key[2] in apps and not outcomes.stopped(data,key[1],key[3],key[2]))
        return plan(apps,data['scroll'],data.get('part','all'),numbers,data['missing'],data)

    order = rounds.schedule(data,schedule,checkpoint)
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
        if (key in seen or outcomes.stopped(data,kind,mode,app) or app in data['left_out'] or app in data['missing'][kind]
                or (mode in ('typing', 'scroll') and app in data['skipped'][mode])):
            if last and number > data.get('complete_through', -1):
                data['complete_through'] = number
                checkpoint()
            continue
        for attempt in range(3):
            row = measure(app, kind, mode, times.get((kind, app), 0))
            if (app == 'compare' and number == 0 and mode == 'word' and 'first_check' not in data
                    and row.get('why') == 'a question from macOS itself'):
                # macOS shows a window of its own while it checks a new copy for the first time.
                # Nobody clicks anything. One more warm-up start, and a second window ends the app.
                data['first_check'] = row
                checkpoint()
                time.sleep(30)
                row = measure(app, kind, mode, 0)
            if row['outcome'] in ('input','not quiet'):
                raise Pause('Mac in use, locked or asleep')
            row.update(round=number, app=app, kind=kind, mode=mode)
            failure = outcomes.fault(row)
            if failure and (outcomes.measured(row) or row.get('covered')):
                row.update(close_fault=failure, outcome='covered window' if row.get('covered') else 'ok')
                failure = None
            # Keep the existing typing retries for a momentary loss of focus.
            retry_typing = (mode=='typing' and attempt<2 and not row.get('covered')
                            and row['outcome'] not in ('ok','dialog','no word','no window','died','window changed'))
            if not failure and not retry_typing:
                break
            data.setdefault('failed_tries', []).append(dict(row))
            if attempt < 2:
                checkpoint()
        runs.append(row)
        end = outcomes.ending(row)
        if end:
            data['endings'].append(end)
        if failure:
            missing = data.setdefault('tool_failures',{}).setdefault(kind,{}).setdefault(mode,{})
            missing[app] = outcomes.PREFIX+failure
        elif end:
            if mode in data['skipped'] and not end['safety']:
                data['skipped'][mode][app] = end['reason']
        elif mode == 'word':
            times[kind, app] = row['word_ms']
        data['complete_through'] = number if last else number-1
        checkpoint()
    data['complete_through'] = rounds.ROUNDS
    if not is_diary:
        data['positions_by_mode'] = {}
        for mode in ('word','memory','scroll'):
            selected = [x for x in data['order'] if x[3]==mode and x[0]]
            if selected:
                turns = [dict(r,mode='word') for r in runs if r['mode']==mode]
                data['positions_by_mode'][mode] = rounds.positions(dict(order=selected,runs=turns))
        main = 'scroll' if data.get('part')=='scroll' else 'word'
        data['positions'] = data['positions_by_mode'].get(main,{})
        checkpoint()
    if is_diary and diary.all_runs(data):
        data['outcome'] = 'ok'


def close(data):
    """The clock ended this set. Its whole rounds count, the same number for every app."""
    through = data['complete_through']
    if data['part'] != 'open' or not tables.LEAST <= through < data['rounds']:
        raise SystemExit('Not enough whole rounds to close this set')
    data.update(planned_rounds=data['rounds'], rounds=through)
    data['order'] = [key for key in data['order'] if key[0] <= through]
    rounds.ROUNDS = tables.ROUNDS = through
    def measure(*_):
        raise SystemExit('A launch is missing')
    collect(data, measure, lambda: None)
    data['summary'] = summarize(data)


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
            if app == 'compare' and kind != 'five':
                continue
            # The scrolling set has one opening per app, only to know when the note stands.
            stats = {} if data.get('part') == 'scroll' else tables.summary(data, kind, app)
            result[kind][app] = stats
            if (kind=='five' and (stats or data.get('part')=='scroll') and data['scroll']
                    and app not in data['left_out'] and app not in data['skipped']['scroll']
                    and app not in data['missing'][kind] and not outcomes.reason(data,kind,'scroll',app)):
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


def binding(directory):
    return {n: hashlib.sha256(steps.read(directory/n)).hexdigest() for n in ('before.json','local.json','ready.json')}


def defer(directory,data,guard,review=False):
    piece = data['pieces'][-1]
    piece['interrupted'] = True
    # A later quiet period never extends permission past the last quiet poll.
    for app,spans in piece['launches'].items():
        piece['launches'][app] = [[start,min(end,guard.safe_until)] for start,end in spans if start<=guard.safe_until]
    save(directory/'local.json',data)
    save(directory/'piece-active',binding(directory))
    if review:
        return
    print('Paused, cleanup waits for 15 quiet minutes')
    raise SystemExit(75)


def reconcile(directory,home,data,guard,kept=None):
    piece = data['pieces'][-1]
    launches = piece['launches']
    before = load(directory/'before.json')
    guard()
    for app in launches:
        if app not in homes.IDS or app=='release':
            raise SystemExit('Unknown launch during cleanup')
        if 'registered '+str(lib.bundle(app)) in before.get(app, {}):
            continue
        if app=='compare':
            diary.withdraw(directory,guard=guard)
        else:
            homes.withdraw(Path(lib.bundle(app)),guard=guard)
    time.sleep(3)
    guard()
    if kept is not None:
        kept.retry(launches,guard)
    after = homes.state(home)
    homes.clean_piece(home,before,after,launches,guard=guard)
    guard()
    current = compare(directory,before,home)
    retained = {n for _,app,path in homes.differences(before,current) if (n:=homes.recent_change(home,app,path))}
    left = kept.wrong() if kept is not None else []
    retained.update(n for n in left if homes.recent(n))
    if retained:
        piece['retained_recent'] = sorted(retained)
        data['not_put_back'] = sorted(set(data.get('not_put_back',[])) | retained)
        print('Recent lists left unchanged',*sorted(retained))
    wrong = homes.unexplained(home,before,current,launches,piece['containers'],retained)
    foreign = 'owner' in piece and not running(['release']) and homes.simplemd_trees(home)!=piece['owner']
    left = [n for n in left if not homes.recent(n)]
    if wrong or foreign or left:
        # Never invalidate the bound checkpoint when a review takes several calls.
        save(directory/'cleanup-review.json',dict(changes=wrong,foreign=foreign,not_put_back=left))
        raise SystemExit('Review home folder changes: '+' '.join([*left,*(n for _,_,n in wrong),
                         *(['installed SimpleMD folders'] if foreign else [])]))
    guard()
    piece.pop('interrupted',None)
    lib.direct_file(directory/'cleanup-review.json',directory).unlink(missing_ok=True)
    save(directory/'local.json',data)
    (directory/'piece-active').unlink()


def resume_cleanup(directory,home,data,copies):
    active = directory/'piece-active'
    piece = data.get('pieces',[{}])[-1]
    if not piece.get('interrupted') or load(active)!=binding(directory):
        raise SystemExit('Previous piece did not finish cleanup. Review the home folder changes.')
    guard = QuietGuard()
    try:
        if guard.poll(float('inf')) < 900:
            raise SystemExit(75)
        kept = homes.Kept.reopen(home,copies,piece)
        reconcile(directory,home,data,guard,kept)
    except (Pause,UnsafeCleanup) as error:
        if str(error) in ('Mac in use, locked or asleep','Input since the start of this piece'):
            raise SystemExit(75)
        raise


def apply_safety_stops(directory,data):
    for name,prior in steps.verify(directory).items():
        for end in prior.get('endings',[]):
            if end['safety']:
                for app in data['apps']:
                    if outcomes.blocks(end,None,None,app,None):
                        data['left_out'].setdefault(app,f"{name} {end['app']} {outcomes.describe(end)}")


def run(directory, shipping, minutes, copies, only=(), previews=False, part='all'):
    lib.prepared(directory)
    deadline = time.monotonic() + minutes*60
    ready = load(directory/'ready.json')
    if ready['recipe'] != recipe():
        raise SystemExit('Scripts changed since preparation')
    result = directory/'local.json'
    active = lib.direct_file(directory/'piece-active',directory)
    if running():
        raise SystemExit('One of the apps is open')
    apps = ready['apps']
    is_diary = part == 'diary'
    film = ready.get('diary', {})
    if is_diary:
        if rounds.ROUNDS != 10:
            raise SystemExit('The diary needs ten rounds')
        text, diary_digest = diary.read(directory/'diary.md', film['sha256'])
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
        if part != 'scroll' and not film.get('rehearsal'):
            if 'compare' in film.get('apps', {}) and (not only or 'compare' in only):
                apps['compare'] = diary.compare_copy(directory, film)
            elif 'compare' in only:
                raise SystemExit('SimpleMD 0.5.0 comparison copy was not prepared')
        texts = lib.notes()
        kinds = KINDS
    uses_compare = is_diary or ('compare' in apps and 'error' not in apps['compare'])
    owner = homes.simplemd_trees(Path.home()) if uses_compare else None
    machine = rounds.machine()
    data = load(result) if result.exists() else dict(
        apps=apps, machine=machine, commit=ready['commit'], reader='picture', kept_profiles=lib.KEEP, runs=[], left_out={},
        missing={k: {} for k in kinds}, skipped={mode: {} if part in ('all', mode) else dict.fromkeys(apps, 'not part of this set')
                                              for mode in ('typing', 'scroll')}, scroll=part not in ('open', 'diary'), part=part, rounds=rounds.ROUNDS,
        calibrations=[], complete_through=-1, started=datetime.now(timezone.utc).isoformat(),
        notes={k: hashlib.sha256(texts[k].encode()).hexdigest() for k in kinds})
    if ready.get('both_memory') and not result.exists():
        data['both_memory'] = True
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
    if active.exists():
        resume_cleanup(directory,Path.home(),data,copies)
    drop_partial(data)
    rounds.select_apps(data)
    apply_safety_stops(directory,data)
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
    backup = copies/datetime.now().strftime('%b%d-%H%M%S-%f')
    kept = homes.Kept(home,backup)
    launches = {}
    guard = QuietGuard()
    piece = dict(launches=launches,containers=containers,backup=backup.name)
    if uses_compare:
        piece['owner'] = owner
    data.setdefault('pieces', []).append(piece)
    active.touch(exist_ok=False)
    signal.signal(signal.SIGTERM, lambda *_: signal.raise_signal(signal.SIGINT))

    def measure(app, kind, mode, after):
        base = lib.VIEWS.get(app, app)
        interval = ()

        def record(row):
            nonlocal interval
            if base in homes.IDS and 'app_start_ns' in row and 'app_end_ns' in row:
                interval = guard.span(row)
                launches.setdefault(base, []).append(interval)
                data['attempted'] = sorted(set(data.get('attempted', [])) | {base})

        try:
            guard.poll(deadline)
            if launches:
                left = [n for n in kept.retry(launches,guard) if not homes.recent(n)]
                if left:
                    raise UnsafeCleanup('Review service files ' + ' '.join(left))
            look = app != 'control' and mode == 'word' and not any(
                r['app'] == app and r['kind'] == kind and r['mode'] == mode for r in data['runs'])
            if is_diary:
                row = diary.launch(app, kind, mode, after, 'picture', texts[kind],
                                   guard=lambda: guard.poll(deadline), audit=look, on_exit=record)
            elif app == 'compare':
                row = diary.launch(app, kind, mode, after, 'picture', texts[kind], word=lib.WORD,
                                   guard=lambda: guard.poll(deadline), audit=look, on_exit=record)
            else:
                row = rounds.launch(app, kind, mode, after, 'picture', texts[kind],
                                    guard=lambda: guard.poll(deadline), audit=look, on_exit=record)
            private = homes.private_files(row.pop('outside', []), home, directory, ready['owners'])
            if private:  # Never print or store the names.
                row = dict(outcome='dialog', why=f'opened {len(private)} files of this Mac')
            return row
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            return dict(outcome='measurement failed', why=type(e).__name__)
        finally:
            if not guard.failure:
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
        if data['complete_through'] == rounds.ROUNDS:
            if is_diary and not diary.complete(data):
                raise SystemExit('Diary set not complete')
            return
        collect(data, measure, lambda: save(result, data))
        data['summary'] = summarize(data)
        if is_diary and not data['summary']:
            raise SystemExit('Diary set not complete')
    except (Pause,UnsafeCleanup) as e:
        if str(e) in ('Mac in use, locked or asleep','Input since the start of this piece'):
            guard.failure = str(e)
        elif str(e) != 'time limit':
            raise
        print('Paused,', e)
    finally:
        save(result,data)
        try:
            reconcile(directory,home,data,guard,kept)
        except SystemExit:
            # Preserve the same quiet-time cutoff for a review on the first call.
            piece['backup_hash'] = hashlib.sha256(steps.read(backup/'hashes.json')).hexdigest()
            defer(directory,data,guard,review=True)
            raise
        except UnsafeCleanup as error:
            if str(error) not in ('Mac in use, locked or asleep','Input since the start of this piece'):
                raise
            piece['backup_hash'] = hashlib.sha256(steps.read(backup/'hashes.json')).hexdigest()
            defer(directory,data,guard)


def unexpected(before, after, launches=None):
    return homes.unexplained(Path.home(),before,after,launches or {})


def compare(directory, before,home=None):
    current = homes.state(home or Path.home())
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
    if homes.unexplained(Path.home(), before, after, piece.get('launches',{}),piece.get('containers'),piece.get('retained_recent',())):
        raise SystemExit('Review the home folder changes')


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('state', 'prepare', 'run', 'clean', 'close'):
        sub = commands.add_parser(name)
        sub.add_argument('path', type=Path, metavar='FILE' if name == 'state' else 'DIR')
        if name == 'prepare':
            sub.add_argument('--diary-standins', action='store_true')
            sub.add_argument('--apart', type=Path, default=Path('apart'))
        if name == 'run':
            sub.add_argument('--minutes', type=int, required=True)
            sub.add_argument('--app', type=Path, required=True)
            sub.add_argument('--copies', type=Path, required=True)
            sub.add_argument('--only', nargs='+', default=[], choices=[*homes.IDS, 'compare'])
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
    elif args.command == 'close':
        data = load(directory/'local.json')
        close(data)
        save(directory/'local.json', data)
    else:
        rounds.ROUNDS = tables.ROUNDS = args.rounds
        run(directory, args.app.resolve(), args.minutes, args.copies.resolve(), args.only, args.previews, args.part)


if __name__ == '__main__':
    main()
