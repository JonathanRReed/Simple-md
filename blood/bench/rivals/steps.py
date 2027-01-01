"""Validate the current directory's step receipts and all rows before advancing."""
import json
import math
from pathlib import Path
import sys

import diary
import lib


def receipt(directory, name):
    path = directory/'ready.json'
    ready = json.loads(path.read_text())
    return dict(step=name, folder=str(directory.resolve()), preparation=path.stat().st_ino,
                recipe=ready['recipe'], commit=ready['commit'])


def verify(directory):
    steps = directory/'steps'
    if steps.is_symlink():
        raise ValueError('Indirect steps folder')
    for name in ('open-1','open-2','scroll','diary','windows','window-work'):
        path = steps/name
        if path.is_symlink() or (path.exists() and json.loads(path.read_text()) != receipt(directory,name)):
            raise ValueError(f'Foreign step marker {name}')
    if any(steps.glob('windows.*')) and not (steps/'window-work').exists():
        raise ValueError('Window checks belong to another preparation')


def mark(directory, name):
    steps = directory/'steps'
    steps.mkdir(exist_ok=True)
    verify(directory)
    with (steps/name).open('x') as f:
        json.dump(receipt(directory,name),f)


def validate(data, name, count):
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
                rows or any(r['mode']=='scroll' for batch in data.get('stopped_rounds',[]) for r in batch) or
                any(data['skipped']['scroll'].get(a) != 'recorder check failed' for a in apps)):
            raise ValueError('Incomplete scrolling after recorder failure')
        print('recorder check failed, nobody was scrolled')
        for app in sorted(apps): print('left out',app,'scroll','recorder check failed')
        return
    stopped = {}
    if scroll:
        if not data.get('calibrated'):
            raise ValueError('Scrolling failed')
        for row in rows:
            app = row['app']
            if row.get('covered') or app in stopped:
                raise ValueError(f'Invalid scrolling row for {app}')
            if row['outcome'] == 'not scrolled' and row['mode'] == 'scroll':
                reason = row.get('why')
                if (app not in apps or app.startswith('ours') or row['kind'] != 'five' or
                        not reason or data['skipped']['scroll'].get(app) != reason):
                    raise ValueError(f'{app} not scrolled: {reason}')
                stopped[app] = reason
            elif row['outcome'] != 'ok':
                raise ValueError(f'Scrolling failed for {app}')
            elif row['mode'] == 'scroll':
                distance = row.get('scroll_distance_lines')
                if type(distance) not in (int, float) or not math.isfinite(distance) or distance <= 0:
                    raise ValueError(f'No scrolling distance for {app}')
    for app in sorted(apps):
        for kind in (('five',) if scroll else ('small','five')):
            why = stopped.get(app) or data['left_out'].get(app) or data['missing'][kind].get(app)
            if why and not app.startswith('ours') and why != 'measured in another group':
                print('left out', app, kind, why)
                continue
            expected = [(i,m) for i in range(count+1) for m in
                        (('word','scroll') if i == 0 else ('scroll',))] if scroll else [
                        (i,m) for i in range(count+1) for m in ('word','memory')]
            seen = [(r['round'],r['mode']) for r in rows if r['app']==app and r['kind']==kind
                    and r['outcome']=='ok' and not r.get('covered')]
            if why or seen != expected:
                raise ValueError(f'{app} {kind} not complete: {why or "missing, duplicate or failed launch"}')


if __name__ == '__main__':
    folder = lib.prepared(sys.argv[1])
    action = sys.argv[2]
    try:
        if action == 'verify':
            verify(folder)
        elif action == 'mark':
            mark(folder,sys.argv[3])
        elif action == 'finish':
            name = sys.argv[3]
            validate(json.loads((folder/(name+'.json')).read_text()), name, int(sys.argv[4]))
            mark(folder, name)
        else:
            sys.exit('Unknown step')
    except (ValueError, KeyError, OSError) as error:
        sys.exit(str(error))
