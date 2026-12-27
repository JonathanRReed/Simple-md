"""Use the outline, tasks and links on generated documents."""
from drive_cases import prove, source

gap = "Across the lake.\n\n"*45
note = "# North\n\n"+gap+"## East\n\n"+gap+"### South\n\n"+gap
hidden = "[Jump](#hidden)\n\n<details>\n<summary>More</summary>\n\n## Hidden\n\nHarbor\n\n</details>\n"
tasks = "- [x] One\n\n~~~\n- [ ] Skip\n~~~\n\n"+gap+"- [ ] Two\n  and more\n\n"+gap
at = tasks.index("- [ ] Two")
prove([
    ("outline", [note], ["menu 34", "key 63275 0", "key 63232 0", "key 13 0", "at East",
                         "menu 34", "menu 34", "key 63273 0", "key 63233 0", "key 63233 0",
                         "key 32 0", "at South", source(note)]),
    ("hidden", [hidden], ["at Jump", "click", "at Harbor", source(hidden)]),
    ("heading", [hidden], ["menu 34", "type Hidden", "key 13 0", "at Harbor", source(hidden)]),
    ("blocks", [gap*3], ["size 900 640", "rail-blocks 24"]),
    ("empty", [""], ["rail-blocks 0"]),
    ("labels", ["- [ ] "+"雪"*121+"\n"], ["menu 41", "choices [ ] "+"雪"*120, "hints Open"]),
    ("tasks", [tasks], ["size 800 600", "menu 186", "info-has 1/2 tasks", "to 740 584", "click",
                        "choices [x] One|[ ] Two", "hints Done|Open", "key 63233 0", "key 13 0", "at Two", source(tasks)]),
    ("edit", [tasks], ["menu 51", "menu 41", "choices [x] One|[ ] Two", "key 63233 0",
                       "key 13 0", f"carets {at},{at}", source(tasks)]),
])
