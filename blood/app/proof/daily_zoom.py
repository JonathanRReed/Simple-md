"""Use the actual zoom menu commands and inspect the displayed page theme."""
from drive_cases import prove, source

body = "# North\n\nAcross the lake."
steps = ["menu 22", "typography 19 1"]
for command, values in [(20, [120,140,160,180,180]), (21, [160,140,120,100,80,70,70]),
                        (20, [90,110,130,150,170,180]), (22,[100])]:
    for percent in values:
        steps += [f"menu {command}", f"typography 19 {percent/100}"]
prove([("zoom", [body], [*steps, source(body)])])
for value, expected in [(0.25, 0.7), (1.25, 1.25), (50, 1.8)]:
    prove([("restored", [body], [f"typography 19 {expected}", source(body)])], state=f"zoom = {value}\n")
