"""Combine the two runners' observations without pooling their samples."""
import json
from pathlib import Path
from statistics import median
import sys

import diary
from lib import APPS, KINDS
from rounds import LETTERS, ROUNDS

METRICS = {'window_ms': 'word', 'word_ms': 'word', 'word_step_ms': 'word', 'memory_mb': 'memory', 'cpu_ms_in_10s': 'memory'}
TYPING = ('key_ms', 'key_p95_ms', 'key_step_ms', 'key_step_p95_ms')
SIZES = ('download_bytes', 'installed_bytes')
STARTUP = {
    'ours-source': 'SimpleMD Blood opens the note at line one in Source.',
    'vscode-source': 'VS Code opens the same file in its source editor with the same startup settings.',
    'zettlr': 'Zettlr opens its formatted editor with onboarding and update checks off.',
    'marktext': 'MarkText is excluded because the publisher reports an unsigned Mac build.',
    'macdown': 'MacDown 3000 opens source beside the preview with Help and updates off.',
    'ours': 'SimpleMD Blood opens one local note in its reading view.',
    'markedit': 'Launch Services opens the note in the MarkEdit source editor.',
    'release': 'SimpleMD 0.5.0 starts Electron and opens one local note in its reading view.',
    'obsidian': 'Obsidian opens a vault and restores its workspace in reading view.',
    'vscode': 'VS Code starts its workbench with Markdown preview selected. Updates, telemetry, AI and welcome pages are off.',
}
READING = {
    'picture': 'First word uses the display time of the first picture where Vision reads the heading in the note. '
               'Word step starts at the previous picture or at window appearance for the first picture. '
               'Heading copies count the panes showing it in that picture.',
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


def p95(values):
    return sorted(values)[(95*len(values) + 99)//100 - 1]


def typing_stats(data, app, rows):
    if app in data['no_typing']:
        return {}
    trials = [r for r in rows if r['mode'] == 'typing' and r['outcome'] == 'ok']
    if (sorted(r['round'] for r in trials) != list(range(ROUNDS+1)) or
            any(len(r['letters']) != LETTERS for r in trials)):
        raise ValueError(f'Incomplete typing for {app}')
    stats = {}
    for field, middle, tail in [('key_ms', *TYPING[:2]), ('step_ms', *TYPING[2:])]:
        groups = [[letter[field] for letter in r['letters']] for r in trials if r['round']]
        for key, statistic in [(middle, median), (tail, p95)]:
            values = [statistic(group) for group in groups]
            stats[key] = dict(value=statistic([v for group in groups for v in group]),
                              min=min(values), max=max(values))
    if stats['key_step_p95_ms']['value'] > 50:
        data['typing_excluded'][app] = 'pictures too far apart (p95 over 50 ms)'
        return {}
    return stats


def summary(data, kind, app):
    if excluded(data, kind, app):
        return {}
    rows = [r for r in data['runs'] if r['kind'] == kind and r['app'] == app]
    stats = {}
    for key, mode in METRICS.items():
        samples = [r for r in rows if r['mode'] == mode and r['outcome'] == 'ok' and not r.get('covered')]
        if sorted(r['round'] for r in samples) != list(range(ROUNDS+1)):
            raise ValueError(f'Incomplete rounds for {app} {kind} {mode}')
        if key == 'memory_mb' and any(r['round'] and r.get('settled') is False for r in samples):
            continue
        values = [r[key] for r in samples if r['round']]
        stats[key] = dict(median=median(values), min=min(values), max=max(values))
    if kind == 'five':
        stats.update(typing_stats(data, app, rows))
    return stats


def comparison(data, kind, app, key):
    def value(a):
        if key in SIZES:
            size = data['apps'][a].get(key)
            if size is not None:
                return dict(median=size, min=size, max=size)
        return data['summary'][kind][a].get(key)

    other, base = value(app), value('ours')
    field = 'value' if key in TYPING else 'median'
    if not other or not base or not base[field]:
        return None, 0, None
    ratio = other[field] / base[field]
    sign = 1 if other['min'] > base['max'] else -1 if other['max'] < base['min'] else 0
    return ratio, sign, round(other[field] - base[field], 3)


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
        for key in ('version', 'source' if app in ('ours', 'ours-source') else 'sha256'):
            if first['apps'][app].get(key) != second['apps'][app].get(key):
                raise ValueError(f'Different {app} {key}')
    deltas, ratios = {}, []
    for data in pair:
        data['typing_excluded'] = dict(data['no_typing'])
        data['summary'] = {k: {a: summary(data,k,a) for a in APPS} for k in KINDS}
    for kind in KINDS:
        deltas[kind] = {}
        for app in APPS[1:]:
            metrics = ['window_ms', 'word_ms', 'memory_mb', 'cpu_ms_in_10s']
            if kind == 'five':
                metrics.extend(TYPING[:2])
            if kind == KINDS[0]:
                metrics.extend(SIZES)
            for key in metrics:
                values, signs, diff = zip(*(comparison(data, kind, app, key) for data in pair))
                agree = signs[0] * signs[1] > 0
                ratios.append(dict(kind='all' if key in SIZES else kind, app=app, metric=key,
                                   ratios=list(values), agree=agree))
                if agree:
                    deltas[kind].setdefault(app, {})[key] = list(diff)
    return dict(machines=pair, startup=STARTUP, published=[PUBLISHED], deltas=deltas, ratios=ratios,
                units='Memory in MiB. CPU in ms per 10 s. Deltas subtract SimpleMD Blood on each Mac.')


def table(result):
    lines = ['Mac\tNote\tApp\tVersion\tDownload B\tInstalled B\tWindow ms\tFirst word ms\tWord step ms\tMemory MiB\tCPU ms per 10 s\tHeading copies\tExcluded']
    for n, data in enumerate(result['machines'], 1):
        for kind in KINDS:
            for app, stats in data['summary'][kind].items():
                info = data['apps'][app]
                row = [n, kind, info['name'], info.get('version', '-'), *(info.get(k, '-') for k in SIZES)]
                for k in METRICS:
                    row.append('{median:g} [{min:g}, {max:g}]'.format(**stats[k]) if k in stats else 'did not settle' if stats else '-')
                counts = {r['heading_count'] for r in data['runs'] if r['app'] == app and r['kind'] == kind
                          and r['round'] and r['outcome'] == 'ok' and 'heading_count' in r}
                row.append(', '.join(map(str, sorted(counts))) or '-')
                row.append(excluded(data, kind, app))
                lines.append('\t'.join(map(str, row)))
    lines.extend(['', f'{ROUNDS} rounds per Mac, median [minimum, maximum].',
                  '', 'Mac\t5 MB note\tKey median ms\tKey p95 ms\tPicture gap median ms\tPicture gap p95 ms\tTyping excluded'])
    for n, data in enumerate(result['machines'], 1):
        for app, stats in data['summary']['five'].items():
            row = [n, data['apps'][app]['name']]
            for key in TYPING:
                row.append('{value:.2f} [{min:.2f}, {max:.2f}]'.format(**stats[key]) if key in stats else '-')
            row.append(excluded(data, 'five', app) or data['typing_excluded'].get(app, ''))
            lines.append('\t'.join(map(str, row)))
    lines.extend(['', f'Typing uses {LETTERS*ROUNDS} letters per Mac. Brackets show the range of the ten round estimates.',
                  'Key times start at key down and end at the first visible change on the middle line.',
                  'A picture gap runs from the previous picture to the changed one.',
                  READING[result['machines'][0]['reader']],
                  'The timer starts just before the launch request. The first word can appear before the preview finishes.',
                  'SimpleMD Blood uses a ZIP of the release build. The other archive sizes come from publisher downloads.',
                  *STARTUP.values(),
                  'Obsidian and VS Code read the MDX text with a .md extension.',
                  'Typora 1.14.18 published download size in bytes\t' + str(PUBLISHED['download_bytes']),
                  '', 'Ratios divide each value by SimpleMD Blood on that Mac.',
                  'Agreement requires separate ranges in the same direction on both Macs.',
                  'Note\tApp\tMeasure\tMac 1\tMac 2\tAgreement'])
    for row in result['ratios']:
        name = result['machines'][0]['apps'][row['app']]['name']
        values = ['-' if r is None else f'{r:.5g}' for r in row['ratios']]
        lines.append('\t'.join([row['kind'], name, row['metric'], *values, 'agree' if row['agree'] else '']))
    return '\n'.join(lines) + '\n'


def diary_table(data):
    title = 'Plant diary for the film (5,000,000 bytes, separate from the scorecard)'
    if data.get('rehearsal'):
        title = 'Rehearsal with stand-ins only. ' + title
    if not diary.complete(data):
        return title + '\nSet not complete.\n'
    lines = [title, 'SHA-256 ' + data['notes']['diary'],
             f"{data['rounds']} rounds, median [minimum, maximum]. Time stops when Vision first reads Today.",
             'App\tVersion\tReadable ms\tMemory MiB']
    if not data.get('rehearsal'):
        lines.insert(-1, 'SimpleMD 0.5.0 runs as Electron with updates, login items and system recents off.')
    for app, info in data['apps'].items():
        stats = summary(data, 'diary', app)
        values = ['{median:g} [{min:g}, {max:g}]'.format(**stats[k]) if k in stats else 'did not settle' for k in ('word_ms', 'memory_mb')]
        lines.append('\t'.join([info['name'], info['version'], *values]))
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
    if len(sys.argv) == 2:
        data = json.loads(Path(sys.argv[1]).read_text())
        if data.get('part') != 'diary':
            sys.exit('Expected the diary set')
        ROUNDS = data['rounds']
        print(diary_table(data), end='')
        sys.exit(0 if diary.complete(data) else 1)
    if not save([json.loads(Path(p).read_text()) for p in sys.argv[1:]], Path('results')):
        sys.exit('No complete pair of measurements on both Macs')
