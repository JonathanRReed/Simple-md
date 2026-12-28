"""An extra row is laid out on either side of the viewport for motion."""
from drive_cases import prove

body="qzxvvqzxvv\n"*120
prove([("spelling",[body],["size 840 430","menu 51","spelling-pass","spelling-visible",
    "to 300 200","scroll -480","spelling-pass","spelling-visible",
    "size 840 650","spelling-pass","spelling-visible"]),
    ("folds",["# First\n"+body+"# Last\n\nqzxvvqzxvv"],["menu 51","menu 95","folded 1",
     "spelling-pass","spelling-visible"])])
