"""Headless proof: Share and Move take the words on the page, and ask only when the person saves by hand. APP-17, SAVE-154."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).parent))
from ways_out import BODY, THEIRS, TYPED, WORDS, run  # noqa: E402

SHARE, MOVE, SHOWN = "context-service 310", "menu 75", "source-bytes Mine-words"
SHARED, NOT_SHARED = "clipboard-is share @NOTE", "clipboard-is before"
START = [*TYPED, "private-paste before", NOT_SHARED]
ASK = "close-asked Save “note.md” before {}?"


def check(tmp, name, trouble, before, after, want, **more):
    got = run(tmp, name, trouble, before, after, **more)
    assert got == want, (name, got, want)


with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(8) as pool:
    tmp = Path(tmp).resolve()
    jobs = []

    def case(name, *a, **k):
        jobs.append(pool.submit(check, tmp, name, *a, **k))

    leave = ["menu 7", "reader-idle", "close-asked", "quit?"]
    share, move = ASK.format("sharing"), ASK.format("moving")
    # Saving by hand: the question names the action. Cancel leaves the file and the page alone.
    case("share-cancel", "", START, ["close-choice cancel", SHARE, "reader-idle", share, NOT_SHARED, SHOWN, "edited 1"], (BODY, None, [WORDS]))
    case("share-save", "", START, ["close-choice save", SHARE, "reader-idle", share, SHARED, SHOWN, "edited 0", *leave], (WORDS, None, []))
    # There is no third answer. Discard counts as Cancel.
    case("share-discard", "", START, ["close-choice discard", SHARE, "reader-idle", share, NOT_SHARED, SHOWN], (BODY, None, [WORDS]))
    case("move-cancel", "", START, ["close-choice cancel", "panel @COPY", MOVE, "reader-idle", move, SHOWN, "edited 1"], (BODY, None, [WORDS]))
    case("move-save", "", START, ["close-choice save", "panel @COPY", MOVE, "reader-idle", move, SHOWN, *leave], (None, WORDS, []))
    # Nothing to save, or the app saves by itself: no question, and the words go along.
    # A few letters in a file that was only opened still count as a slip of the hand, so type more.
    typed, long = ["writing-select 0 0", "type Mine-and-much-more-"], b"Mine-and-much-more-words"
    auto, seen = {"autosave": True}, f"source-bytes {long.decode()}"
    case("share-clean", "", ["menu 51", "private-paste before"], [SHARE, "reader-idle", "close-asked", SHARED, *leave], (BODY, None, []))
    case("share-auto", "", ["menu 51", "private-paste before"], [*typed, SHARE, "reader-idle", "close-asked", SHARED, seen, *leave],
         (long, None, []), **auto)
    case("move-auto", "", ["menu 51"], [*typed, "panel @COPY", MOVE, "reader-idle", "close-asked", seen, *leave],
         (None, long, []), **auto)
    case("share-slip", "", ["menu 51", "private-paste before"], [*TYPED[1:3], SHARE, "reader-idle", share, NOT_SHARED, SHOWN], (BODY, None, [WORDS]), **auto)
    # A copy that is refused just before does not stop the note itself from going out.
    case("share-after-copy", "", START, ["panel @NOTE", "menu 74", "close-choice save", SHARE, "notice-idle", share, SHARED, "edited 0"], (WORDS, None, [WORDS]))
    case("share-locked", "", ["menu 44", "review 1", "private-paste before"], [SHARE, "reader-idle", "close-asked", SHARED], (BODY, None, []))
    # A save that does not work shares nothing.
    case("share-changed", "changed", START, ["close-choice save", SHARE, "reader-idle", NOT_SHARED, SHOWN], (THEIRS, None, [WORDS]))
    if sys.platform != "win32":
        case("share-refused", "folder", START, ["close-choice save", SHARE, "reader-idle", share, NOT_SHARED,
             "notice-is The file or folder is read-only. Use Save As. The file was not shared.", SHOWN], (BODY, None, [WORDS]))

    bad = [j.exception() for j in jobs if j.exception()]
    for e in bad:
        print("BAD", str(e)[:900], flush=True)
    assert not bad, f"{len(bad)} of {len(jobs)}"
    print(f"{len(jobs)} shares and moves took the right words.", flush=True)
