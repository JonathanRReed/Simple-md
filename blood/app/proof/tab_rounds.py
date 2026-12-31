"""Keep each note's selection, edits and history through a shuffled tab strip."""
import random
import re
from drive_cases import prove, source


def positions(text):
    return "carets " + " ".join(f"{hit.start()},{hit.end()}" for hit in re.finditer(b"pier", text.encode()))


def shuffled(seed):
    rng = random.Random(seed)
    notes, actions = [], []
    order = list(range(5))
    for i in order:
        words = [rng.choice(["pier", "shell", "猫", "🛟", "café"]) for _ in range(15)]
        text = f"pier {i} " + " ".join(words) + "\npier"
        notes.append(text)
        if i:
            actions.append(f"open {{{i}}}")
        actions += ["menu 51", "writing-select 0 4", "menu 164", positions(text),
                    "menu 195", "carets 0,4", "menu 196", positions(text),
                    "type [", source(text.replace("pier", "[pier]"))]

    pinned = []
    for _ in range(15):
        slot = rng.randrange(len(order))
        i = order[slot]
        actions += [f"menu {108+slot}", source(notes[i].replace("pier", "[pier]")), "menu 39"]
        if i in pinned:
            pinned.remove(i)
        else:
            pinned.append(i)
        order.remove(i)
        order.insert(len(pinned)-1 if i in pinned else len(order), i)
        names = "|".join(f"round{seed}-{j}.md" for j in order)
        actions += ["menu 194", "choices "+names, "menu 194"]

    for slot, i in enumerate(order):
        text = notes[i]
        actions += [f"menu {108+slot}", "menu 54", source(text), positions(text),
                    "menu 55", source(text.replace("pier", "[pier]")), "menu 54", positions(text)]
    return f"round{seed}", notes, actions


for seed in (73, 127, 509):
    # The app settles after every step in each long shuffle.
    prove([shuffled(seed)], timeout=45)

# Pin the first tab. Cancelling on the next tab must keep the last one too.
prove([("close", ["Keep", "On disk", "Next"], [
    "menu 39", "open {1}", "menu 51", "writing-select 0 2", "type Off", "open {2}",
    "menu 108", "close-choice cancel", "menu 184", "tab-count 3",
    "menu 109", source("Off disk"), "close-choice discard", "menu 101",
    "tab-count 2", "menu 38", "in-read", source("On disk"), "menu 194",
    "choices close-0.md|close-2.md|close-1.md", "selected-control close-1.md"])])

# Reopen a fresh pair after saving both divider positions.
pair = ["North", "South"]
prove([
    ("set", pair, ["open {1}", "menu 92", "move-split 38", "ratio 38",
                   "menu 193", "move-stack 62", "stack 62", "menu 7", "quit?"]),
    ("check", pair, ["open {1}", "menu 193", "stack 62", "menu 92", "ratio 38",
                     "menu 108", "focused-reader {0}", "menu 188", "focused-reader {1}"]),
])
