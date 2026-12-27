"""Compare the editor to vim.tsv, derived from Vim 9.1's bundled reference chapters.

Each help field identifies /usr/share/vim/vim91/doc/CHAPTER.txt.
The emoji row requires a Mac grapheme step. Vim can split a joined emoji.
The undo column records this editor's edit transactions.
"""
import csv
from pathlib import Path
import re

from writing import check, run


def keys(sequence):
    for key in re.split("(<Esc>|<Enter>)",sequence):
        if key=="<Esc>":
            yield "key 27 0"
        elif key=="<Enter>":
            yield "key 13 0"
        elif key:
            yield "type "+key


def decode(s):
    return s.replace(r"\r","\r").replace(r"\n","\n")


cases=list(csv.DictReader(Path(__file__).with_suffix(".tsv").read_text().splitlines(),delimiter="\t",quoting=csv.QUOTE_NONE))
for mode in (51,59,84):
    for case in cases:
        raw=decode(case["before"])
        steps=[f"menu {mode}","menu 167","vim-mode NORMAL",*keys(case["keys"]),
               "vim-mode NORMAL",check(decode(case["after"])),*(["menu 54"]*int(case["undos"])),check(raw)]
        try:
            run(raw,steps)
        except Exception:
            print(mode,case,flush=True)
            raise
print(len(cases),"Vim cases passed in all three modes")
