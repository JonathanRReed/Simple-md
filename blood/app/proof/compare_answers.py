"""Headless proof: the comparison's count and answers, also on a locked note. SAVE-232, SAVE-233, SAVE-234, LOCK-03.

The dialogs themselves are in app/proof/compare_sheet.m, linux/compare-test.c and windows/compare_test.cpp.
"""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).parent))
from ways_out import run  # noqa: E402

LINES = [f"line {i}" for i in range(12)]
MINE = ["Mine-line 0", *LINES[1:]]
bodies = {
    # One place changed on both sides, one added on disk, one removed there: three places, not two or four.
    "many": "\n".join(["Theirs 0", *LINES[1:5], "new a", "new b", *LINES[5:9], *LINES[10:]]),
    "one": "\n".join(["Theirs 0", *LINES[1:]]),
    "endings": "\r\n".join(MINE),
}
asked = {"many": "Compare 3 different", "one": "Compare 1 different", "endings": "Compare 0 endings"}
TYPED = ["menu 51", "writing-select 0 0", "type Mine-", "reader-idle"]
KNOWN = ["menu 52", "reader-idle"]
SHOWN = "source-bytes " + "␊".join(MINE)


def check(tmp, name, theirs, after, note, copy, drafts, lock=False):
    body, got_mine = "\n".join(LINES).encode(), "\n".join(MINE).encode()
    text = {"mine": got_mine, "theirs": bodies[theirs].encode(), None: None}
    got = run(tmp, name, "changed", TYPED, [*KNOWN, *(["lock-now"] if lock else []), *after],
              body=body, theirs=bodies[theirs].encode())
    want = (text[note], text[copy], [text[i] for i in drafts])
    assert got == want, (name, got, want)


with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(8) as pool:
    tmp = Path(tmp).resolve()
    jobs = []

    def case(name, *a, **k):
        jobs.append(pool.submit(check, tmp, name, *a, **k))

    for theirs, ask in asked.items():
        ask = "close-asked " + ask
        leave = ["menu 7", "reader-idle", "close-asked", "quit?"]
        case(theirs + "-cancel", theirs, ["menu 83", "reader-idle", ask, SHOWN], "theirs", None, ["mine"])
        case(theirs + "-keep", theirs, ["close-choice keep", "menu 83", "reader-idle", ask, SHOWN, *leave], "mine", None, [])
        case(theirs + "-disk", theirs, ["close-choice disk", "menu 83", "reader-idle", ask, *leave], "theirs", None, [])
        case(theirs + "-copy", theirs, ["close-choice copy", "panel @COPY", "menu 83", "reader-idle", ask, SHOWN, *leave], "theirs", "mine", [])
    # Two orders at once: the first answer settles the conflict, so the second has nothing left to choose.
    case("twice", "one", ["close-choice disk keep", "menu 83", "menu 60", "reader-idle", "close-asked Compare 1 different",
                          "menu 7", "reader-idle", "quit?"], "theirs", None, [])

    # Locked: the file can't be written over in any way. A copy somewhere else is fine.
    ask = "close-asked Compare 1 different, locked"
    case("locked-cancel", "one", ["menu 83", "reader-idle", ask, SHOWN, "review 1"], "theirs", None, ["mine"], lock=True)
    case("locked-keep", "one", ["close-choice keep", "menu 83", "reader-idle", ask, SHOWN, "review 1"], "theirs", None, ["mine"], lock=True)
    case("locked-force", "one", ["menu 60", "reader-idle", "close-asked", SHOWN, "review 1"], "theirs", None, ["mine"], lock=True)
    case("locked-save", "one", ["menu 52", "reader-idle", "close-asked", SHOWN, "review 1"], "theirs", None, ["mine"], lock=True)
    case("locked-same", "one", ["approved-panel @NOTE", "menu 53", "reader-idle", SHOWN], "theirs", None, ["mine"], lock=True)
    case("locked-sheet-copy", "one", ["close-choice copy", "panel @COPY", "menu 83", "reader-idle", ask, SHOWN], "theirs", "mine", ["mine"], lock=True)
    case("locked-copy", "one", ["panel @COPY", "menu 53", "reader-idle", SHOWN], "theirs", "mine", ["mine"], lock=True)

    bad = [j.exception() for j in jobs if j.exception()]
    for e in bad:
        print("BAD", str(e)[:900], flush=True)
    assert not bad, f"{len(bad)} of {len(jobs)}"
    print(f"{len(jobs)} comparisons counted and answered.", flush=True)
