"""Fold the source of a review document without activating an editor."""
from drive_cases import prove, source

chapter = "# North\n\nHarbor\n\n# South\n\nFerry"
prove([("menu", [chapter], [
       "writing-menu false true true false true",
       "menu 59", "writing-menu true true false false true",
       "menu 84", "writing-menu true true true false true",
       "menu 51", "writing-menu true true true false true",
       "menu 50", "menu 44", "writing-menu false false true false true",
       "menu 312", "writing-menu false false true true true",
       "menu 95", "folded 1", "menu 96", "folded 0", "review 1", source(chapter)]),
       ("inspect", [chapter], ["menu 44", "menu 312", "inspected-lines 0,2,4,6",
       "menu 95", "folded 1", "inspected-lines 0,4,6", "menu 96", "folded 0",
       "inspected-lines 0,2,4,6", "menu 190", "folded 2", "inspected-lines 0,4",
       "menu 191", "inspected-lines 0,2,4,6", "key 27 0", "at Harbor", "at Ferry",
       "menu 312", "menu 95", "menu 187", "at Harbor", "collapsed 0",
       "menu 312", "inspected-lines 0,2,4,6", "menu 62", "review 1", source(chapter)])])
