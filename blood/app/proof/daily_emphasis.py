from drive_cases import prove, source

cases = []
for i, (body, tag, part, expected) in enumerate([
    ("foo_bar_baz",63,"bar","foo_*bar*_baz"), ("foo*bar*baz",63,"bar","foobarbaz"),
    ("foo**bar*baz",63,"bar","foo***bar**baz"), (r"\*word*",63,"word",r"\**word**"),
    ("___word___",63,"word","__word__"), ("`**word**`",62,"word","`****word****`"),
    ("~~word~",144,"word","~~~~word~~~"), ("- *item*",63,"*item*","- item"),
    ("> ***quote***",62,"***quote***","> *quote*"),
    ("say hello world",62,"hello ","say **hello** world"),
    ("one\r\n\r\ntwo",62,"one\r\n\r\ntwo","**one**\r\n\r\n**two**"),
    ('x"quoted"y',62,'"quoted"','**x"quoted"y**'),
]):
    a = body.index(part)
    cases.append((f"style{i}", [body], ["menu 51",f"writing-select {a} {a+len(part)}",f"menu {tag}",
        source(expected),"menu 54",source(body)]))
prove(cases)
