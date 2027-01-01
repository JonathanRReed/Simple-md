"""Disposable hosted Mac only. Do an app's Finder previews leave when they are taken out again?"""
from pathlib import Path
import shutil
import subprocess
import time

import homes
import lib
import local
import prepare
import rounds

KEYS = ('plugin ', 'registered ')


def seen(home):
    """Registered previews and apps, and the default app for Markdown files."""
    state = homes.state(home)
    return dict(defaults=state['defaults'],
                parts=sorted(k for items in state.values() for k in items if k.startswith(KEYS)),
                order=subprocess.check_output(['pluginkit', '-m', '-p', 'com.apple.quicklook.preview'], text=True).splitlines())


def main():
    lib.require_runner()
    home = Path.home()
    dest = Path(lib.RUN, 'apart')
    dest.mkdir()
    prepare.compile_measure()
    apps = {a: prepare.prepare(a) for a in ('release', 'markedit', 'obsidian', 'macdown')}
    installed = Path('/Applications', lib.SOURCE['release'])
    subprocess.run(['ditto', lib.bundle('release'), installed], check=True)
    subprocess.run([homes.REGISTER, '-f', installed], check=True)
    shutil.rmtree(lib.bundle('release'))
    for extension in (installed/'Contents/PlugIns').glob('*.appex'):
        subprocess.run(['pluginkit', '-a', extension], check=True)
    time.sleep(5)
    before = seen(home)
    output = dict(before=before, checks={})
    print('before', before['defaults'], len(before['parts']), flush=True)
    text = lib.notes()['small']
    for app in ('markedit', 'obsidian', 'macdown'):
        lib.PROGRAM[app] = apps[app]['executable']
        row = rounds.launch(app, 'small', 'word', 0, 'picture', text)
        during = seen(home)
        homes.withdraw(Path(lib.bundle(app)), guard=lib.require_runner)
        after = []
        for wait in (3, 30):
            time.sleep(wait)
            after.append(seen(home))
        output['checks'][app] = dict(outcome=row['outcome'], during=during, after=after)
        added = [p for p in during['parts'] if p not in before['parts']]
        print(app, row['outcome'], 'added', len(added), 'default app changed', during['defaults'] != before['defaults'],
              'left', [sum(p not in before['parts'] for p in a['parts']) for a in after],
              'same as before', [a == before for a in after], flush=True)
        local.save(dest/'extensions.json', output)
    # Again without the copies, at once and some minutes later.
    for app in output['checks']:
        shutil.rmtree(Path(lib.RUN, app))
    output['gone'] = []
    for wait in (5, 200):
        time.sleep(wait)
        output['gone'].append(seen(home))
    local.save(dest/'extensions.json', output)
    print('copies deleted, same as before', [a == before for a in output['gone']], flush=True)
    clean = all(a == before for c in output['checks'].values() for a in c['after']) and all(a == before for a in output['gone'])
    if not clean or any(c['outcome'] != 'ok' for c in output['checks'].values()):
        raise SystemExit('Something is left, or an app did not open')


if __name__ == '__main__':
    main()
