"""Find in rendered prose, code, disclosures and repeated results."""
from drive_cases import prove, source

text = "One **red** boat, RED boat and red boat."
spaces = "A   blue **boat**.\n\n```\nA   blue boat\n```\n"
details = "<details>\n<summary>More</summary>\n\nHarbor\n\n</details>\n"
limit = "😀"*256
prove([
    ("cases", ["Cat cat cAt cut"], ["menu 14", "type cat", "match 3 0",
        "find-case", "click", "match 1 0", "menu 87", "match 1 0", "menu 13", "type c.t",
        "find-query c.t", "match 3 0", "find-case", "click", "match 4 0", "menu 87", "match 0 0"]),
])
prove([
    ("resume", [text], ["menu 14", "type red boat", "match 3 0", "menu 15", "match 3 1",
                        "key 27 0", "match 0 0", "menu 14", "match 3 1", "menu 16",
                        "match 3 0", "key 27 0", "menu 16", "match 3 2", source(text)]),
    ("focus", [text], ["menu 14", "type re", "find-focus 1", "type d", "find-focus 1",
                       "match 3 0", "find-case", "click", "match 2 0", "key 27 0",
                       "find-focus 0", "menu 14", "match 2 0", "find-case", "click", "match 3 0"]),
    ("spaces", [spaces], ["menu 14", "type A blue boat", "match 1 0", source(spaces)]),
    ("literal", [spaces], ["menu 14", "type A   blue boat", "match 2 0", source(spaces)]),
    ("pattern", [limit], ["menu 14", "menu 87", "type "+limit, "match 1 0", "type x",
                          "find-error Pattern too long", "info-has Pattern too long", "key 127 0", "match 1 0", "menu 87"]),
    ("mixed", ["Cabin cabin\n\n🌙 cabin 月 CABIN\n\ncabin"],
        ["menu 14", "menu 87", "type c.b.n", "match 5 0", "find-case", "click", "match 3 0",
         "menu 15", "match 3 1", "menu 13", "type 月", "match 1 0", "find-case", "click", "menu 87"]),
    ("gap", ["North "+"water "*800+"\n\nNorth"], ["menu 14", "menu 87", "type Nor.h",
        "match 2 0", "pattern-gap", "match 2 0", "find-error", "menu 87"]),
    ("dense", ["cat " * 5001], ["menu 14", "menu 87", "type ca.", "match 5001 0",
                                "info-has 1 of 5001", "type [", "find-error Invalid pattern", "info-has Invalid pattern", "menu 87"]),
    *[(f"fault{fault}",["North North"],["menu 14","menu 87","type Nor.h","match 2 0",
        "pattern-fault "+fault,"match 0 0","find-error "+message,"info-has "+message,
        "menu 87","find-error","menu 87","match 2 0","menu 87",source("North North")])
        for fault,message in [("2","Search timed out"),("3","Search timed out"),("4","Search timed out"),("internal","Search failed")]],
    ("disclosure", [details], ["menu 14", "type Harbor", "match 1 0", "at Harbor", source(details)]),
])
