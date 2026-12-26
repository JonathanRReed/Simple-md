"""Render the old reader on the left, Blood on the right. Use mac-slot."""
import os
from pathlib import Path
import subprocess
import sys

assert os.environ.get('MAC_SLOT_HELD')
root = Path(__file__).resolve().parents[2]
out = root/'build/themes'
out.mkdir(exist_ok=True,parents=True)
source = root/'app/proof/live.md'
old = (root/'spikes/page/reference.ts').read_text()
for i,name in enumerate(['editorial','github','solarized','contrast']):
    folder = out/name
    folder.mkdir(exist_ok=True)
    settings = f'{{...DEFAULT_SETTINGS,themeLight:"{name}-light",themeDark:"{name}-dark"'
    if i == 1:
        settings += ',readingStyle:"github"'
    driver = folder/'reference.ts'
    driver.write_text(old.replace('settings:DEFAULT_SETTINGS','settings:'+settings+'}'))
    with (folder/'log').open('w') as log:
        subprocess.run(['bun',driver],env=dict(os.environ,READER_FILE=str(source),READER_OUT=str(folder)),
                       stdout=log,stderr=log,check=True,timeout=35)
    for mode in ['light','dark']:
        new = folder/f'{mode}.png'
        subprocess.run([sys.argv[1],'--headless-render',source,new,'--width','760','--height','760',
                        '--theme',mode,'--colors',str(i)]+(['--github-style'] if i==1 else []),check=True)
        subprocess.run(['magick',folder/f'old-{mode}.png',new,'+append','-resize','840x','-strip',
                        out/f'{name}-{mode}.png'],check=True)
