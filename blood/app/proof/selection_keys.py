"""Selection history, mixed cursors, and independent review folds."""
from drive_cases import prove, source

word = "one one one"
chapter = "# One\n\nHarbor\n\n# Two\n\nFerry"
prove([
    ("selections", [word], ["menu 51", "source-drag 4 7", "menu 163", "carets 4,7 8,11",
                            "menu 164", "carets 0,3 4,7 8,11", "menu 195", "carets 4,7 8,11",
                            "menu 195", "carets 4,7", "menu 196", "menu 196", "carets 0,3 4,7 8,11",
                            "type [", source("[one] [one] [one]"), "menu 54", source(word),
                            "carets 0,3 4,7 8,11", "menu 55", source("[one] [one] [one]")]),
    ("empty", [word], ["menu 51", "menu 164", "carets 0,3 4,7 8,11", "menu 195", "carets 0,0"]),
    ("mixed", ["one\n"], ["menu 51", "source-drag 0 3", "menu 165", "carets 0,3 4,4",
                         "type (", source("(one)\n("), "menu 54", source("one\n")]),
    ("locked", [chapter], ["menu 44", "at Harbor", "menu 95", "collapsed 1", "off-page Harbor",
                           "menu 96", "at Harbor", "menu 190", "collapsed 2", "off-page Ferry",
                           "menu 14", "type Ferry", "match 1 0", "at Ferry", "collapsed 1",
                           "key 27 0", "menu 191", "collapsed 0", "at Harbor", "review 1", source(chapter)]),
])
