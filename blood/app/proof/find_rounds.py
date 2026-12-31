"""Compare repeated Find with a fresh search of each generated note."""
from drive_cases import prove, source
import random
import re


def searches(seed):
    rng = random.Random(seed)
    words = ["cart", "cost", "coat", "COAT", "猫", "shore", "⛵", "café"]
    raw = "coat cart " + " ".join(rng.choices(words, k=70))
    actions = ["menu 14", "type coat", "find-focus 1"]
    count = raw.lower().split().count("coat")
    actions += [f"match {count} 0", "menu 87", "menu 13", "type c..t"]
    count = len(re.findall("c..t", raw, re.I))
    actions += [f"match {count} 0", "menu 16", f"match {count} {count-1}",
                "key 27 0", "find-focus 0", "menu 15", f"match {count} 0",
                "menu 15", f"match {count} 1", "menu 87", "key 27 0", source(raw)]
    return f"search{seed}", [raw], actions


prove([searches(i) for i in range(10)])
prove([
    ("replace", ["North"], ["in-read", "hardware-key 3 5", "carets 0,0", "menu 79",
                            "menu 187", "menu 44", "menu 71", "in-read", "review 1", source("North")]),
    ("goto", ["North"], ["in-read", "menu 70", "carets 0,0", "writing-select 0 5",
                         "hardware-key 14 5", "find-board North", source("North")]),
])
