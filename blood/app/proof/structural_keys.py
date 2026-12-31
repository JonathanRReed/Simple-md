"""From the driver's one-character event to the end of the first edited CPU frame.
Run from blood under heavy. Each line of output includes all 30 samples in ms.
"""
from pathlib import Path
import json
import os
import statistics
import subprocess
import sys
import tempfile

import performance as perf
from typing_work import PIECE

MODES = {"Source": 51, "Live": 59, "Side": 84}
PLACES = ("top", "middle", "end")
EDITS = {
    "letter": ("md", "North", "x", " coast."),
    "fence": ("md", "``", "`", ""),
    "mdx-letter": ("mdx", "<Callout>\n\nNorth", "x", " coast.\n\n</Callout>"),
    "component": ("mdx", "<Callout>\n\nNorth coast.\n\n</Callout", ">", ""),
}


def fixture(size, place, edit):
    suffix, left, key, right = EDITS[edit]
    def prose(length):
        parts = []
        i = 0
        while length >= 500:
            part = PIECE.format(i, "")
            if suffix == "mdx" and i % 10 == 0:
                part = "<Callout>\n\nMind the gap.\n\n</Callout>\n\n" + part
            parts.append(part)
            length -= len(part)
            i += 1
        if length:
            parts.append("p"*(length-2)+"\n\n")
        return "".join(parts)
    rest = size - len(left) - len(right)
    before = {"top": 0, "middle": rest//2, "end": rest}[place]
    prefix = prose(before)+left
    body = prefix+right+("\n\n"+prose(rest-before-2) if place != "end" else "")
    assert len(body.encode()) == size
    return suffix, body, len(prefix), key


def measure(mode, place, size, edit, compare=None):
    suffix, body, pos, key = fixture(size, place, edit)
    with tempfile.TemporaryDirectory(dir="build/tmp") as folder:
        perf.home = Path(folder).resolve()/"session-proof"
        perf.home.mkdir()
        profile = perf.home/"profile"
        profile.mkdir()
        (profile/"config").write_text("autosave=false\nui-motion=off\nspellcheck=false\n")
        env = dict(os.environ, HOME=str(perf.home), SIMPLEMD_BLOOD_HOME=str(profile),
                   SIMPLEMD_BLOOD_EDIT_ONLY=str(perf.home), SIMPLEMD_BLOOD_DRAW="cpu")
        note = perf.home/("Key."+suffix)
        note.write_text(body)
        tag = MODES[mode]
        steps = ["size 900 640", f"menu {tag}", f"active-mode {tag}", f"writing-select {pos} {pos}"]
        if compare is not None:
            from watch_words_git_parity import git
            git(perf.home, "init", "-b", "main")
            note.write_text(body.replace("The ferry","The boat",1))
            git(perf.home, "add", note.name)
            git(perf.home, "commit", "-m", "Baseline")
            note.write_text(body)
            state="git-drawn" if compare else "git-state false 0 0 0 []"
            if compare:
                steps.append("menu 317")
            steps += ["stay 350", state]
        for i in range(30):
            steps += ["type "+key, f"carets {pos+1},{pos+1}"]
            if i == 29:
                expected = body[:pos]+key+body[pos:]
                steps += ["source-bytes "+expected.replace(" ", "␠").replace("\n", "␊")]
            steps += ["menu 54", f"carets {pos},{pos}"]
        steps += ["source-bytes "+body.replace(" ", "␠").replace("\n", "␊"), f"active-mode {tag}"]
        if compare is not None:
            steps += ["stay 350", state]
        _, _, frames, actions, _ = perf.run(steps, [note], env)
        samples = perf.durations(frames, actions, "type")
        assert len(samples)==30 and all(f[2]==1 and f[3]==size+1 for _,f in samples), samples[:2]
        assert note.read_text()==body
        times = [round(ms,6) for ms,_ in samples]
        return dict(mode=mode, place=place, bytes=size, key=edit, median=statistics.median(times),
                    worst=max(times), samples=times, load=os.getloadavg())


if __name__=="__main__":
    assert os.environ["MAC_SLOT_HELD"]
    Path("build/tmp").mkdir(parents=True, exist_ok=True)
    if "--reuse" not in sys.argv:
        perf.build()
    print(json.dumps(dict(commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
                          load=os.getloadavg())), flush=True)
    for size in (10000,100000,1000000):
        if any(x.isnumeric() for x in sys.argv[1:]) and str(size) not in sys.argv: continue
        for place in PLACES:
            for mode in MODES:
                for edit in EDITS:
                    if "--git" in sys.argv:
                        # Alternate which member of the pair gets the first run.
                        flip=(list(MODES).index(mode)+PLACES.index(place)+list(EDITS).index(edit))%2==0
                        for enabled in (flip,not flip):
                            result=measure(mode,place,size,edit,enabled)
                            print(json.dumps(dict(result,compare=enabled)),flush=True)
                    else:
                        print(json.dumps(measure(mode, place, size, edit)), flush=True)
