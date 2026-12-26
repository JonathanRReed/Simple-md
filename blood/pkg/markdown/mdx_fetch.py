"""Only fetch pinned source files for the offline parser comparison."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import subprocess
import sys

assert os.environ.get('MAC_SLOT_HELD')
home = Path(__file__).resolve().parent
out = home.parents[1]/'build/mdx'
out.mkdir(parents=True, exist_ok=True)
def fetch(pair):
    index,row = pair
    split,repo,commit,path = row.split('\t')
    name = out/f'{"site-" if manifest.stem == "mdx-sites" else ""}{split}-{index}.mdx'
    if name.exists():
        return True
    url = f'https://raw.githubusercontent.com/{repo}/{commit}/{path}'
    data = subprocess.run(['curl','-g','-fsS','--max-time','12','--retry','1','--max-filesize','100000',url],capture_output=True)
    if data.returncode:
        return False
    name.write_bytes(data.stdout)
    return True

manifest = home.parent/'page/mdx-components.tsv' if sys.argv[1:] == ['components'] else home/'mdx.tsv'
if sys.argv[1:] == ["sites"]:
    manifest = home.parent/"page/mdx-sites.tsv"
with ThreadPoolExecutor(2) as pool:
    print('Fetched', sum(pool.map(fetch, enumerate(manifest.read_text().splitlines()))))
