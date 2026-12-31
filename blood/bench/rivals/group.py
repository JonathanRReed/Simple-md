"""One Mac can't finish ten rounds of all apps in time. Two Macs share a group, and SimpleMD Blood is in both."""
import json
from pathlib import Path
import sys

GROUPS = (('vscode', 'vscode-source', 'obsidian'), ('markedit', 'zettlr', 'macdown', 'release'))


def choose(apps, mac):
    group = ('ours', 'ours-source') + GROUPS[(mac-1)//2]
    for app, info in apps.items():
        if app not in group:
            info.setdefault('error', 'measured on the other Macs')
    return apps


if __name__ == '__main__':
    path = Path(sys.argv[1])
    path.write_text(json.dumps(choose(json.loads(path.read_text()), int(sys.argv[2]))))
