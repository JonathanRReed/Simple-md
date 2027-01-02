"""Send key packets and menu equivalents separately. The driver bypasses AppKit."""
from concurrent.futures import ThreadPoolExecutor
import sys
from night_edits import MODES, play, exact, select

body = "# Title\n\n- [ ] Ship\n\n[Lost](absent.md)\n\nKeep"
panels = {
    "Palette": ["menu 36", "type Outline", "choices Outline"],
    "Quick": ["menu 35", "picker-row Night.md"],
    "Tasks": ["menu 41", "choices [ ] Ship"],
    "Outline": ["menu 34", "outline-is 1"],
    "Tabs": ["menu 194", "menu 189", "choices Night.md"],
    "Folder": ["menu 37", "picker-row Night.md"],
    "Links": ["menu 98", "link-state complete", "choices absent.md"],
    "Find": ["menu 14", "find-focus 1"],
    "Image": ["reader-idle"],
    "Sort": ["menu 85", "choices Name|Count"],
}
actions = {
    "keys": ["key 98 1", "key 105 1", "key 120 1", "key 118 1", "key 122 1", "key 122 3",
             "key 107 8", "key 100 8", "key 104 8", "key 116 8", "type x", "key 127 0"],
    "cut": ["menu 57"], "paste": ["menu 12"], "bold": ["menu 62"], "comment": ["menu 99"],
    "task": ["menu 67"], "undo": ["menu 54"],
}


def probe(args):
    mode, name, action = args
    raw = body if name != "Sort" else "| Name | Count |\n| --- | --- |\n| Z | 1 |\n| A | 2 |"
    if name=="Image":
        raw = "Intro\n\n![Moon](moon.png)\n\nShip"
    start = []
    raw_now = raw
    if mode:
        start.append(f"menu {mode}")
        if action == "undo":
            start += [select(raw,0,0), "type x", exact("x"+raw)]
            raw_now = "x"+raw
        a = raw_now.index("Ship")
        start.append(select(raw_now,a,a+4))
    elif name != "Sort":
        start.append("read-select 15 19")
    panel = panels[name]
    if name=="Image":
        panel = ["reader-idle", *(["inside-image","option-click"] if mode==59 else ["menu 49"]), "picture moon.png"]
    steps = [*start, "private-paste pasted", *panel, exact(raw_now)]
    for key in actions[action]:
        steps += [key, exact(raw_now)]
    try:
        play(sys.argv[1], raw, steps, image=name=="Image")
    except AssertionError as error:
        return f"{mode} {name} {action} {error}"


if __name__ == "__main__":
    cases = [(m,p,a) for m in (0,*MODES) for p in panels for a in actions
             if not (m and p in ("Find","Sort")) and not (m==51 and p=="Image") and not (not m and a=="undo")]
    with ThreadPoolExecutor(max_workers=2) as pool:
        failures = [error for error in pool.map(probe,cases) if error]
    print(f"{len(cases)} checks, {len(failures)} failures")
    print(*failures,sep="\n")
    assert not failures
