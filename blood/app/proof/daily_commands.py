"""Compare editor commands with the old inline-command and local-link fixtures."""
from drive_cases import prove, source

mdx = "## Before <i>after</i>\n\n<h2>Raw <em>Title</em></h2>\n\n[before](#before-after) [raw](#raw-title)"
cases = [
    ("first-heading", ["Title"], ["menu 51","type-before-block 148 ##␠",source("Title"),
        "menu 54",source("## Title"),"menu 54",source("Title")]),
    ("first-task", ["Ship"], ["menu 51","type-before-block 67 -␠[␠]␠",source("- [x] Ship"),
        "menu 54",source("- [ ] Ship"),"menu 54",source("Ship")]),
    ("unicode", ["a猫bé猫\nx"], ["menu 51", "menu 167", "type f猫", "carets 1,1", "type ;",
        "carets 7,7", "type fx", "carets 7,7", "type F猫", "carets 1,1", "menu 167", source("a猫bé猫\nx")]),
    ("preview-mdx", ["<Card>\n\n**Harbor**\n\n</Card>"], ["menu 84", "divider 50", "at Harbor",
        "writing-select 10 16", "type Bay", "at Bay", "off-page Harbor", "menu 54", "at Harbor",
        source("<Card>\n\n**Harbor**\n\n</Card>")]),
    ("first", ["Title line\n\nBody"], ["menu 51", "writing-select 16 16", "type  typed",
        "writing-select 3 3", "menu 148", source("## Title line\n\nBody typed"),
        "menu 148", source("Title line\n\nBody typed"), "menu 54", source("## Title line\n\nBody typed"),
        "menu 54", source("Title line\n\nBody typed")]),
    ("fenced", ["Intro\n\n```js\nconst line40 = 40;\n```"], ["menu 59", "at line40", "click",
        "writing-state 20,20,false Intro␊␊```js␊const␠line40␠=␠40;␊```"]),
    ("short", ["# One\n\nShort"], ["size 900 640", "rail-blocks 0", "rail-drag 20 130",
        "progress 0 0", "at Short"]),
    ("rail", ["Lake.\n\n"*100], ["size 900 640", "rail-view start", "rail-drag 20 125",
        "progress 99 101", "rail-view end", "rail-drag 80 -20", "progress 0 0", "rail-view start"]),
    ("fence", ["---\ntitle: Test\n...\n\n# Body"], ["menu 51", "menu 95", "folded 0",
        "writing-select 16 19", "type ---", "writing-select 0 0", "menu 95", "folded 1",
        "menu 96", "writing-select 16 19", "type ...", "writing-select 0 0", "menu 95", "folded 0",
        source("---\ntitle: Test\n...\n\n# Body")]),
    ("newline", ["\n"], ["menu 51", "menu 13", "menu 62", source("\n"), "carets 0,1"]),
    ("locked", ["Hello"], ["menu 44", "menu 13", *[step for tag in [62, 63, 144, 145, 64]
        for step in (f"menu {tag}", "review 1", "in-read", source("Hello"))]]),
    ("missing-mdx", [mdx+" [missing](#missing)"], ["menu 98", "link-state complete", "choices #missing"]),
    ("fragments-mdx", [mdx], ["menu 98", "link-state complete", "choices", source(mdx)]),
    ("zen", ["Lake"], ["menu 51", "menu 94", "zen 1", "menu 167", "type i", "vim-mode INSERT",
        "key 27 0", "vim-mode NORMAL", "zen 1", "key 27 0", "zen 1", "menu 167", source("Lake")]),
    ("motion", ["axbxcxd"], ["menu 51", "menu 167", "type fx", "carets 1,1", "type ;",
        "carets 3,3", "type ,", "carets 1,1", "type $Fx", "carets 5,5", "type Tx",
        "carets 4,4", "type 0td", "carets 5,5", "type 0tx", "carets 0,0", "type ;", "carets 2,2",
        "type 02fx", "carets 3,3", "type fz", "carets 3,3", source("axbxcxd"),
        "type 0dfx", source("bxcxd"), "menu 54", source("axbxcxd"), "menu 167"]),
]
protected = "\n\n".join(["```ts\nconst x = 1\n```", "~~~\ntilde code\n~~~", "    indented code",
    "$$\nx = y\n$$", "> $$\n> x = y\n> $$", "- $$\n  x = y\n  $$", "***",
    "| Header |\n| --- |\n| Cell |", "[label]: https://example.test", "<div>\nHTML block\n</div>"])


def blocks(mark):
    return (f"---\ntitle: Keep me\n---\n\n{mark}Opening{mark}\n\n{mark}Title{mark}\n=====\n\n"
            f"{protected}\n\n> {mark}Quote{mark}\n\n- [ ] {mark}Task{mark}\n\n{mark}End{mark}")


for tag, mark in [(62, "**"), (63, "*"), (144, "~~")]:
    command = f"menu {tag}"
    mixed = f"{mark}one\ntwo{mark}\n\nthree"
    cases.append((f"mixed{tag}", [mixed], ["menu 51", "menu 13", command,
        source(mixed[:-5]+mark+"three"+mark), command, source("one\ntwo\n\nthree")]))
    cases.append((f"blocks{tag}", [blocks("")], ["menu 51", "menu 13", command,
        source(blocks(mark)), "menu 54", source(blocks(""))]))
prove(cases)
