"""Validate the current directory's step receipts and all rows before advancing."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

import diary
import lib
import outcomes
import rounds

SETS = ('open-1', 'open-2', 'diary', 'scroll')


def read(path):
    path = lib.direct_file(path, path.parent)
    with open(path, 'rb', opener=lambda p,flags: os.open(p, flags | os.O_NOFOLLOW)) as stream:
        if os.fstat(stream.fileno()).st_nlink != 1:
            raise ValueError(f'Linked file {path}')
        return stream.read()


def write(path, raw):
    path = lib.direct_file(path, path.parent)
    stream = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            stream.write(raw)
        lib.direct_file(temp, path.parent).replace(lib.direct_file(path, path.parent))
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


def save(path, value):
    write(path, (json.dumps(value, indent=2)+'\n').encode())


def receipt(directory, name, count=None, *, announce=False, raw=None, omitted=None):
    path = directory/'ready.json'
    ready = json.loads(read(path))
    marker = dict(step=name, folder=str(directory.resolve()), preparation=path.stat().st_ino,
                  recipe=ready['recipe'], commit=ready['commit'])
    # The hosted diary-only rehearsal explicitly marks the other steps as omitted.
    if (name in ('open-1','open-2','scroll','windows') and diary.hosted() and ready.get('apps') == {}
            and ready.get('diary', {}).get('rehearsal')):
        return dict(marker, omitted='hosted diary rehearsal'), None
    # Only the window checks can be left out of a run on a person's Mac, with the reason in the receipt.
    if name == 'windows' and omitted:
        return dict(marker, omitted=omitted), None
    data = None
    if name in SETS:
        if raw is None:
            raw = read(directory/(name+'.json'))
        data = json.loads(raw)
        count = data['rounds'] if count is None else count
        validate(data, name, count, announce=announce)
        marker.update(rounds=count, sha256=hashlib.sha256(raw).hexdigest())
    elif name == 'windows':
        steps = directory/'steps'
        raw = read(steps/'windows.done')
        if not raw or raw != read(steps/'windows.list'):
            raise ValueError('Incomplete window checks')
        marker.update(sha256=hashlib.sha256(raw).hexdigest(),
                      version=read(steps/'windows.version').decode().strip())
    elif name != 'window-work':
        raise ValueError('Unknown step')
    return marker, data


def verify(directory, *, final=False):
    steps = lib.direct_directory(directory/'steps', directory)
    for suffix in ('done','list','version'):
        lib.direct_file(steps/('windows.'+suffix), steps)
    if any(steps.glob('windows.*')) and not (steps/'window-work').exists():
        raise ValueError('Window checks belong to another preparation')
    results = {}
    for name in (*SETS,'windows','window-work'):
        path = lib.direct_file(steps/name, steps)
        if not path.exists():
            if final and name != 'window-work':
                raise ValueError(f'Missing step marker {name}')
            continue
        try:
            saved = json.loads(read(path))
            expected, data = receipt(directory, name, saved.get('rounds'), omitted=saved.get('omitted'))
            if saved != expected:
                raise ValueError('Foreign step marker or changed result')
            if data is not None:
                results[name] = data
            elif final and 'omitted' in saved:
                print('omitted', name, saved['omitted'])
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as error:
            raise ValueError(f'Cannot verify {name}: {error}') from error
    return results


def mark(directory, name, count=None, omitted=None):
    steps = lib.direct_directory(directory/'steps', directory)
    steps.mkdir(exist_ok=True)
    verify(directory)
    marker, _ = receipt(directory, name, count, announce=True, omitted=omitted)
    path = lib.direct_file(steps/name, steps)
    if path.exists():
        raise ValueError(f'Step already marked: {name}')
    pending = lib.direct_file(steps/(name+'.pending'), steps)
    if pending.exists():
        if json.loads(read(pending)) != marker:
            raise ValueError(f'{name} changed during publication')
        pending.replace(lib.direct_file(path, steps))
    else:
        save(path, marker)


def start_windows(directory, version, plan):
    steps = directory/'steps'
    if not (steps/'window-work').exists():
        mark(directory, 'window-work')
    verify(directory)
    if (steps/'windows.list').exists() or not version or not plan:
        raise ValueError('Invalid window plan')
    write(steps/'windows.version', (version+'\n').encode())
    write(steps/'windows.done', b'')
    write(steps/'windows.list', plan)


def checkpoint(directory, name, *, resume=False, count=None):
    if name not in SETS:
        raise ValueError('Unknown set')
    local = lib.direct_file(directory/'local.json', directory)
    result = lib.direct_file(directory/(name+'.json'), directory)
    steps = lib.direct_directory(directory/'steps', directory)
    steps.mkdir(exist_ok=True)
    pending = lib.direct_file(steps/(name+'.pending'), steps)
    if lib.direct_file(steps/name, steps).exists():
        raise ValueError(f'Step already marked: {name}')
    if pending.exists():
        # The previous call stopped before either rename, or between them.
        if (directory/'piece-active').exists():
            raise ValueError('Cleanup did not complete')
        raw = read(local if local.exists() else result)
        marker, _ = receipt(directory, name, count, raw=raw)
        if json.loads(read(pending)) != marker:
            raise ValueError(f'{name} changed during publication')
        if local.exists():
            write(result, raw)
            local.unlink()
        mark(directory, name, count)
        return
    if resume and not result.exists() and not local.exists():
        return
    raw = read(local if local.exists() else result)
    data = json.loads(raw)
    if data['part'] != name.split('-')[0]:
        raise ValueError('Checkpoint belongs to another set')
    if resume:
        if not local.exists():
            write(local, raw)
        return
    if not local.exists():
        raise ValueError('Missing local checkpoint')
    if data['complete_through'] == count:
        marker, _ = receipt(directory, name, count, raw=raw)
        save(pending, marker)
    write(result, raw)
    local.unlink()


def validate(data, name, count, *, announce=True):
    if data['part'] != name.split('-')[0] or data['complete_through'] != count or data['rounds'] != count:
        raise ValueError(f'{name} not complete')
    if name == 'diary':
        if not diary.complete(data):
            raise ValueError('Diary set not complete')
        return
    apps = {'ours','ours-source'}
    if name != 'open-2':
        apps.update(('vscode','vscode-source','obsidian','zettlr','markedit'))
    if name != 'open-1':
        apps.add('macdown')
    scroll = name == 'scroll'
    rows = data['runs']
    if scroll and not data['scroll']:
        attempts = data.get('calibrations', [])[-3:]
        misses = {'recorder missed at least 2%', 'control lost at least 2% of pictures',
                  'needs a 120 Hz main screen'}
        if (len(attempts) != 3 or any(a['outcome'] not in misses for a in attempts) or
                any(r.get('round') != 0 for r in rows) or
                any(data['skipped']['scroll'].get(a) != 'recorder check failed' for a in apps)):
            raise ValueError('Incomplete scrolling after recorder failure')
        if announce:
            if rows or data.get('stopped_rounds'):
                print('recorder check failed, no scrolling rounds counted')
            else:
                print('recorder check failed, nobody was scrolled')
            for app in sorted(apps): print('left out',app,'scroll','recorder check failed')
        return
    failed = outcomes.exclusions(data)
    stopped = {}
    if scroll:
        if not data.get('calibrated'):
            raise ValueError('Scrolling failed')
        for row in rows:
            app = row.get('app')
            if not app or app in stopped:
                raise ValueError(f'Invalid scrolling row for {app}')
            if (row['mode']=='word' and row['round']==0 and row['outcome']=='no word'
                    and data['missing']['five'].get(app)==row.get('why','no word')):
                stopped[app] = row.get('why','no word')
                continue
            if outcomes.fault(row):
                continue
            if row.get('covered'):
                raise ValueError(f'Invalid scrolling row for {app}')
            if row['outcome'] == 'not scrolled' and row['mode'] == 'scroll':
                reason = row.get('why')
                if (app not in apps or row['kind'] != 'five' or
                        not isinstance(reason,str) or not reason.strip() or data['skipped']['scroll'].get(app) != reason):
                    raise ValueError(f'{app} not scrolled: {reason}')
                stopped[app] = reason
            elif row['outcome'] != 'ok':
                raise ValueError(f'Scrolling failed for {app}')
            elif row['mode'] == 'scroll':
                if not outcomes.moved(row):
                    raise ValueError(f'No scrolling distance for {app}')
    if any(app not in apps or kind not in ('five',) + (() if scroll else ('small',))
           or mode not in (('word','scroll') if scroll else ('word','memory'))
           or not 0 <= n <= (0 if scroll and mode=='word' else count)
           for (kind,mode,app),n in failed.items()):
        raise ValueError('Unexpected failed launch')
    for app in sorted(apps):
        for kind in (('five',) if scroll else ('small','five')):
            why = stopped.get(app) or data['left_out'].get(app) or data['missing'][kind].get(app)
            if why and app not in stopped and not app.startswith('ours') and why != 'measured in another group':
                if announce:
                    print('left out', app, kind, why)
                continue
            expected = [(i,m) for i in range(count+1) for m in
                        (('word','scroll') if i == 0 else ('scroll',))] if scroll else [
                        (i,m) for i in range(count+1) for m in ('word','memory')]
            actual = [r for r in rows if r['app']==app and r['kind']==kind]
            expected = [(i,m) for i,m in expected if i<=failed.get((kind,m,app),count)]
            if app in stopped:
                if announce:
                    print('left out',app,kind,why)
                expected = expected[:len(actual)]
            elif why:
                raise ValueError(f'{app} {kind} not complete: {why}')
            if ([(r['round'],r['mode']) for r in actual] != expected or
                    any((r['outcome']!='ok' or r.get('covered')) and not outcomes.fault(r)
                        for r in (actual[:-1] if app in stopped else actual))):
                raise ValueError(f'{app} {kind} not complete: missing, duplicate or failed launch')


def summary(directory):
    for file, d in verify(directory, final=True).items():
        rounds.print_positions(d, file)
        measures = 'scroll' if file == 'scroll' else 'opening and memory'
        for app, reason in d.get('left_out', {}).items():
            if reason != 'measured in another group':
                print('left out', file, app, measures, reason)
        for kind,modes in d.get('tool_failures',{}).items():
            for mode,apps in modes.items():
                for app,reason in apps.items(): print('left out',file,app,kind,mode,reason)
        for kind, apps in d.get('missing', {}).items():
            for app, reason in apps.items(): print('left out', file, app, kind, measures, reason)
        if file == 'scroll':
            for app, reason in d['skipped']['scroll'].items(): print('left out', file, app, 'scroll', reason)
        for row in d.get('runs', []):
            if row.get('round') and row.get('settled') is False:
                print(file, row['app'], row['kind'], 'memory not settled in round', row['round'])


if __name__ == '__main__':
    try:
        folder = lib.prepared(sys.argv[1])
        action = sys.argv[2]
        if action == 'verify':
            verify(folder)
        elif action == 'mark':
            mark(folder, sys.argv[3], omitted=' '.join(sys.argv[4:]) or None)
        elif action == 'finish':
            mark(folder, sys.argv[3], int(sys.argv[4]))
        elif action in ('resume','publish'):
            checkpoint(folder, sys.argv[3], resume=action=='resume', count=int(sys.argv[4]))
        elif action == 'through':
            print(json.loads(read(folder/'local.json'))['complete_through'])
        elif action == 'start-windows':
            start_windows(folder, sys.argv[3], sys.stdin.buffer.read())
        elif action == 'window-done':
            path = folder/'steps/windows.done'
            write(path, read(path)+(sys.argv[3]+'\n').encode())
        elif action == 'summary':
            summary(folder)
        else:
            sys.exit('Unknown step')
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as error:
        sys.exit(str(error))
