"""Check each sampled label against the two exported themes and the native text runs.

Run on saved probe outputs. A line error with no paint is an explicit fallback.
Keep the original occurrence counts in words.py as an independent comparison.
"""
import argparse
from collections import Counter
import html
import json
from pathlib import Path
import re
import unicodedata
from xml.etree import ElementTree as ET


def decoded(value):
    value = html.unescape(value).casefold().replace(r'\n', ' ')
    value = re.sub(r'</?(?:strong|em|b|i|u|s|sub|sup|ins|br)\s*/?>', '', value)
    value = re.sub(r'</?(?:hr|align(?:=left)?)\s*/?>', '', value)
    value = value.replace('#quot;', '"').replace('#amp;', '&').replace('#colon;', ':').replace('#semi;', ';')
    return unicodedata.normalize('NFC', value)


def plain(value):
    return ''.join(c for c in decoded(value) if c.isalnum())


def visible(path):
    if not path.exists() or not path.stat().st_size:
        return []
    return [''.join(t.itertext()) for t in ET.parse(path).iter()
            if t.tag.endswith('}text') and t.get('fill') != 'none']


def declarations(source, model, native, reference):
    """Use the original source as the filter, never a synthesized axis tick."""
    expected = {}
    body = plain('\n'.join(s for s in source.splitlines() if not s.strip().startswith('%%')))
    def add(label, origin):
        key = plain(label)
        if key and (origin!='reference' or not key.isdecimal()) and key in body:
            expected.setdefault(key, (label, origin))
    titles = re.findall(r'(?im)^[ \t]*title(?:[ \t]*:|[ \t]+)[ \t]*(.+)$', source)
    if titles:
        add(titles[-1].strip(), 'title')
    if isinstance(model.get('title'), str):
        add(model['title'], 'title')
    # Check whole labels as well as individual SVG lines. A quoted colon
    # must not reduce an entire point to the prefix before the colon.
    if model.get('type') == 'quadrantChart':
        for label in re.findall(r'(?m)^\s*"([^"]+)"(?:[:]{3}[\w-]+)?\s*:\s*\[', source):
            add(label, 'point')
    if model.get('type') == 'sankey':
        # Pele appends a rounded, generated total to the station name.
        for station in model['nodes']:
            add(station['id'], 'station')
    else:
        for text in reference:
            add(text, 'reference')
    # A reference renderer can miss a label too. Look for ordinary
    # explicitly delimited declarations independently in the source.
    if model.get('type') in ('flowchart','agentflow','swimlane'):
        hidden = {node for group in model.get('subgraphs', [])
                  if (group.get('metadata') or {}).get('view') == 'collapsed'
                  for node in group.get('nodes', [])}
        declared = {}
        for match in re.finditer(r'([\w-]+)[\[({](?:"([^"\n]+)"|([^\]})\n]+))[\]})]', source):
            node, quoted, bare = match.groups()
            if node in model.get('nodes', {}) and node not in hidden:
                # The last explicit declaration of a node sets its label.
                declared[node] = quoted
        for label in declared.values():
            if label:
                add(label, 'declaration')
        for label in re.findall(r'(?:-->|==>|-\.->)\s*\|([^|\n]+)\|', source):
            add(label, 'edge')
    if model.get('type') == 'sequence':
        for label in re.findall(r'(?im)^[ \t]*(?:participant|actor)\s+\S+\s+as\s+(.+)$', source):
            add(label, 'participant')
    if model.get('type') in ('gantt','journey','timeline'):
        for label in re.findall(r'(?im)^[ \t]*section[ \t]+(.+)$', source):
            add(label, 'section')
    for item in native['items']:
        role = item['role']
        if role in {'node','edge','step','task','note','section','period','event','block','point',
                    'region','file','cause','field','axis','curve','slice','leaf','terminal','name'}:
            if role=='node' and native['kind'].startswith('gitGraph'):
                for part in item['text'].splitlines():
                    add(part, role)
            else:
                add(item['text'], role)
        if role == 'flow':
            add(item['id'], 'source')
            add(item['target'], 'target')
    return expected


class CaptionIndex:
    """Match across wrapped runs, never partway into the next word."""
    def __init__(self, labels):
        tokens = []
        self.ends = {0}
        length = 0
        for label in labels:
            for part in re.findall(r'[^\W_]+', decoded(label)):
                tokens.append(part)
                length += len(part)
                self.ends.add(length)
        self.text = ''.join(tokens)

    def __contains__(self, key):
        pos = self.text.find(key)
        while pos >= 0:
            if pos in self.ends and pos+len(key) in self.ends:
                return True
            pos = self.text.find(key,pos+1)
        return False


def evaluate(path):
    def suffix(ext):
        return Path(str(path)+ext)
    native = json.loads(suffix('.new').read_text())
    model = json.loads(suffix('.old').read_text())
    expected = declarations(path.read_text(), model, native, visible(suffix('.old.svg')))
    themes = {name: suffix('.'+name+'.svg') for name in ('light','dark')}
    fallback = bool(native['error']) and native['error'].startswith('Line ') and not native['labels'] and all(
        file.exists() and file.stat().st_size == 0 for file in themes.values())
    seen = {'scene': CaptionIndex(native['labels'])}
    seen.update({name: CaptionIndex(visible(file)) for name,file in themes.items()})
    missing = []
    if not fallback:
        for key,(label,origin) in expected.items():
            absent = [name for name,text in seen.items() if key not in text]
            if absent:
                missing.append(dict(label=label,origin=origin,absent=absent))
    return dict(file=path.name, kind=native['kind'], labels=len(expected), fallback=fallback,
                error=native['error'], missing=missing)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directories', nargs='+', type=Path)
    args = parser.parse_args()
    failed = False
    for root in args.directories:
        totals = Counter()
        with open(root.name+'-labels.jsonl','w') as out:
            for file in sorted(root.glob('sheet-*.mmd')):
                row = evaluate(file)
                print(json.dumps(row,ensure_ascii=False),file=out)
                totals.update(cases=1, labels=row['labels'], fallback=int(row['fallback']),
                              flagged=int(bool(row['missing'])), missing=len(row['missing']))
                failed |= bool(row['missing']) or bool(row['error'] and not row['fallback'])
        if not totals['cases']:
            raise ValueError(f'No samples under {root}')
        print(root.name,dict(totals))
    if failed:
        raise SystemExit(1)


if __name__=='__main__':
    main()
