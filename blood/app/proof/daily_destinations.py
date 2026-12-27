"""Distinguish empty and stale choices from ordinary search misses."""
from drive_cases import prove, source

tasks = "- [ ] North\n- [x] South"
prove([
    ("empty", ["Ordinary prose"], ["menu 34", "info-has No headings", "menu 34", "menu 41",
                                   "info-has No tasks in this file", "key 27 0"]),
    ("missing", ["[Lost](missing.md)"], ["at Lost", "click", "info-has missing.md isn't there"]),
    ("heading", ["[Lost](#absent)"], ["at Lost", "click", "notice-is There is no #absent in this document"]),
    ("back", ["Only"], ["menu 30", "notice-is Nothing to go back to.", "menu 31",
                        "notice-is Nothing to go forward to.", source("Only")]),
    ("stale", [tasks], ["menu 41", "choices [ ] North|[x] South", "stale-tasks", "key 13 0",
                        "notice-is Could not find that task in the source.", source(tasks)]),
])
