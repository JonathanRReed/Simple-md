"""Only fetch pinned source files for the offline parser comparison."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import subprocess

assert os.environ.get('MAC_SLOT_HELD')
home = Path(__file__).resolve().parent
out = home.parents[1]/'build/mdx'
out.mkdir(parents=True, exist_ok=True)
def fetch(pair):
    index,row = pair
    split,repo,commit,path = row.split('\t')
    name = out/f'{split}-{index}.mdx'
    if name.exists():
        return True
    url = f'https://raw.githubusercontent.com/{repo}/{commit}/{path}'
    data = subprocess.run(['curl','-fsS','--max-time','12','--retry','1','--max-filesize','100000',url],capture_output=True)
    if data.returncode:
        return False
    name.write_bytes(data.stdout)
    return True

with ThreadPoolExecutor(2) as pool:
    print('Fetched', sum(pool.map(fetch, enumerate((home/'mdx.tsv').read_text().splitlines()))))
