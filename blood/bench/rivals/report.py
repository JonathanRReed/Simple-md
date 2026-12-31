"""Combine the two runners' observations without pooling their samples."""
import json
from pathlib import Path
from statistics import median
import sys

from lib import APPS, KINDS
from rounds import ROUNDS

METRICS = {'window_ms': 'word', 'word_ms': 'word', 'word_step_ms': 'word', 'memory_mb': 'memory', 'cpu_ms_in_10s': 'memory'}
SIZES = ('download_bytes', 'installed_bytes')
STARTUP = {
    'ours': 'SimpleMD Blood opens one local note in its reading view.',
    'markedit': 'MarkEdit opens the Markdown source in its editor.',
    'obsidian': 'Obsidian opens a vault and restores its workspace in reading view.',
    'vscode': 'VS Code starts its workbench with Markdown preview selected. Updates, telemetry, AI and welcome pages are off.',
}
READING = {
    'picture': 'First word uses the arrival time of the first picture where Vision reads "Sunflower". '
               'Word step starts at the previous picture or at window appearance for the first picture. '
               'The table shows the observed gaps, which can exceed the 50 ms target.',
    'accessibility': 'First word measures when the app exposes "Sunflower" through accessibility. '
                     'The text can appear earlier or later. Word step starts when the previous check began, '
                     'or when the first check began if it found the word.',
    'unavailable': 'Neither screen capture nor accessibility was available.',
}
# Published HTTP Content-Length. No launch or local copy of Typora.
PUBLISHED = dict(name='Typora', version='1.14.18', download_bytes=15711799,
                 source='https://downloads.typora.io/mac/Typora-1.14.18.dmg')


def excluded(data, kind, app):
    return data['left_out'].get(app) or data['missing'][kind].get(app, '')


def summary(data, kind, app):
    if excluded(data, kind, app):
        return {}
    rows = [r for r in data['runs'] if r['kind'] == kind and r['app'] == app]
    stats = {}
    for key, mode in METRICS.items():
        samples = [r for r in rows if r['mode'] == mode and r['outcome'] == 'ok' and not r.get('covered')]
        if sorted(r['round'] for r in samples) != list(range(ROUNDS+1)):
            raise ValueError(f'Incomplete rounds for {app} {kind} {mode}')
        values = [r[key] for r in samples if r['round']]
        stats[key] = dict(median=median(values), min=min(values), max=max(values))
    return stats


def combine(pair):
    first, second = pair
    if first['machine']['boot'] == second['machine']['boot']:
        raise ValueError('Expected two Mac sessions')
    for key in ('commit', 'notes', 'reader'):
        if first[key] != second[key]:
            raise ValueError(f'Different {key} on each Mac')
    for app in APPS:
        if any('error' in data['apps'][app] for data in pair):
            continue
        for key in ('version', 'source' if app == 'ours' else 'sha256'):
            if first['apps'][app].get(key) != second['apps'][app].get(key):
                raise ValueError(f'Different {app} {key}')
    deltas = {}
    for data in pair:
        data['summary'] = {k: {a: summary(data,k,a) for a in APPS} for k in KINDS}
    for kind in KINDS:
        deltas[kind] = {}
        for app in APPS[1:]:
            if any(excluded(data, kind, a) for data in pair for a in (app, 'ours')):
                continue
            for key in (*METRICS, *SIZES):
                if key == 'word_step_ms':  # Sampling interval, not app performance
                    continue
                diff = []
                for data in pair:
                    def value(a):
                        if key in SIZES:
                            return data['apps'][a][key]
                        return data['summary'][kind][a][key]['median']
                    diff.append(round(value(app) - value('ours'), 3))
                if diff[0] * diff[1] > 0:
                    deltas[kind].setdefault(app, {})[key] = diff
    return dict(machines=pair, startup=STARTUP, published=[PUBLISHED], deltas=deltas,
                units='Memory in MiB. CPU in ms per 10 s. Deltas subtract SimpleMD Blood on each Mac.')


def table(result):
    lines = ['Mac\tNote\tApp\tVersion\tDownload B\tInstalled B\tWindow ms\tFirst word ms\tWord step ms\tMemory MiB\tCPU ms per 10 s\tExcluded']
    for n, data in enumerate(result['machines'], 1):
        for kind in KINDS:
            for app, stats in data['summary'][kind].items():
                info = data['apps'][app]
                row = [n, kind, info['name'], info.get('version', '-'), *(info.get(k, '-') for k in SIZES)]
                for k in METRICS:
                    row.append('{median:g} [{min:g}, {max:g}]'.format(**stats[k]) if stats else '-')
                row.append(excluded(data, kind, app))
                lines.append('\t'.join(map(str, row)))
    lines.extend(['', f'{ROUNDS} rounds per Mac, median [minimum, maximum].',
                  READING[result['machines'][0]['reader']],
                  'The timer starts just before process launch. The first word can appear before the preview finishes.',
                  'SimpleMD Blood uses a ZIP of the release build. The other archive sizes come from publisher downloads.',
                  *STARTUP.values(),
                  'Obsidian and VS Code read the MDX text with a .md extension.',
                  'Typora 1.14.18 published download size in bytes\t' + str(PUBLISHED['download_bytes']),
                  '', 'Note\tApp minus SimpleMD Blood\tMetric\tMac 1\tMac 2'])
    for kind, apps in result['deltas'].items():
        for app, metrics in apps.items():
            for key, (x,y) in metrics.items():
                lines.append(f'{kind}\t{app}\t{key}\t{x}\t{y}')
    return '\n'.join(lines) + '\n'


def save(pair, dest):
    dest.mkdir(exist_ok=True)
    try:
        result = combine(pair)
    except ValueError as e:
        # The workflow still uploads the raw data when the two Macs cannot be compared.
        (dest/'results.json').write_text(json.dumps(dict(machines=pair, error=str(e)), indent=2)+'\n')
        return False
    (dest/'results.json').write_text(json.dumps(result, indent=2)+'\n')
    (dest/'table.txt').write_text(table(result))
    return any(all(not excluded(data, kind, a) for a in ('ours', other) for data in pair)
               for other in APPS[1:] for kind in KINDS)


if __name__ == '__main__':
    if not save([json.loads(Path(p).read_text()) for p in sys.argv[1:]], Path('results')):
        sys.exit('No complete pair of measurements on both Macs')
