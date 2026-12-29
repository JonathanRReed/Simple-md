"""Check the 180 historical hand decisions against the corresponding HTML exports."""
from collections import Counter
from pathlib import Path
import argparse

from content import inspect
from project_pages import rows

# MDX-PROJECTS.md, "Development comparison" at 681f9e26 and "Third draw" at fafc18bf.
HAND = {
    "d": {0, 1, 2, 16, 17, 18, 24, 26, 32, 40, 41, 42, 48, 49, 56, 57, 58, 64, 72},
    "p": set(range(50)) - {0, 1, 3, 5, 6, 7, 8, 9, 12, 15, 17, 18, 30, 37, 43, 44, 46},
    "n": set(range(50)) - {2, 3, 12, 24, 35, 36, 37, 38, 39, 47},
    "h": {2, 3, 4, 7, 9, 10, 11, 12, 13, 14, 18, 20, 21, 22, 24, 25, 26, 27, 28, 29,
          30, 31, 33, 34, 37, 39, 40, 44, 45, 46, 48},
}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("projects", type=Path)
    ap.add_argument("second", type=Path, help="681f9e26 exports of the first 80")
    ap.add_argument("third", type=Path, help="fafc18bf exports of the last 100")
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args()
    total = Counter()
    for group, folder in [(rows(False), args.second), (rows(True), args.third), (rows(False, True), args.third)]:
        counts = Counter()
        for key, repo, rev, path, blob in group:
            root = args.projects.resolve() / repo
            page = root / path
            misses = inspect(page.read_text(), (folder / (key + ".html")).read_bytes(), page, root)
            human = int(key[1:]) in HAND[key[0]]
            counts[human, not misses] += 1
            if args.show and human == bool(misses):
                print(key, "overlooked" if not misses else misses)
        print("hand, checker", counts)
        total.update(counts)
    assert sum(total.values()) == 180
    print(total, "agreed", total[True, True] + total[False, False])
