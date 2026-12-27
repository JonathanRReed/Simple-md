"""Read, search and browse a locked note. Check the lock after every command."""
from drive_cases import prove, source

note = "# Review\n\n- [ ] Check\n\n"+"Water.\n\n"*50+"<details>\n<summary>More</summary>\n\nHarbor\n\n</details>\n"
steps = ["menu 44", "review 1", "open {0}", "review 1", "in-read"]
for name in ("Follow Tail", "Tasks"):
    steps += ["menu 36", "type "+name, "choices "+name, "key 13 0"]
    if name == "Tasks":
        steps += ["choices [ ] Check", "key 13 0", "at Check"]
    else:
        steps += ["tail-on", "menu 43"]
    steps += ["review 1", source(note)]
steps += ["menu 14", "type Harbor", "match 1 0", "at Harbor", "key 27 0", "review 1"]
for tag in (51, 54, 55, 67, 71, 84, 99):
    steps += [f"menu {tag}", "in-read", "review 1", source(note)]
steps += ["menu 44", "review 0", "menu 51", "carets 0,0", source(note)]
prove([("review", [note], steps)])
