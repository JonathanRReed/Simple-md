"""Use only generated notes. Every expected edit includes the exact line endings."""
from drive_cases import prove, source

cases = []
for mode in (51, 59, 84):
    start = [f"menu {mode}", "menu 167", "writing-select 0 0"]
    def case(name, body, steps):
        cases.append((f"{name}{mode}", [body], start + steps + ["menu 167"]))

    case("visual", "abc\ndef", ["type vlO", "carets 0,2", "key 27 0", "type gv",
        "vim-mode VISUAL", "carets 0,2", "type d", source("c\ndef")])
    case("line", "abc\ndef\nghi", ["type Vj", "key 27 0", "type gv", "vim-mode VISUAL LINE",
        "carets 0,8", "type d", source("ghi")])
    for key in (113, 118):
        case(f"block{key}", "a猫c\r\nd🎈f\r\nghi", [f"key {key} 8", "type jl", "vim-mode VISUAL BLOCK",
            "carets 0,4 6,11", "type O", "type j", "carets 0,4 6,11 14,16", "type o",
            "key 27 0", "type gv", "carets 0,4 6,11 14,16", "type d", source("c\r\nf\r\ni"),
            "menu 54", source("a猫c\r\nd🎈f\r\nghi")])
    case("macro", "one\ntwo\nthree", ["type qaAX", "key 27 0", "type qj@aj@@",
        source("oneX\ntwoX\nthreeX")])
    case("register", "oak pine", ['type "ayiwA', "key 114 8", "type a", "key 27 0",
        source("oak pineoak")])
    for i, (keys, body, expected) in enumerate([
        (">j", "abc\r\ndef", "  abc\r\n  def"), ("<<", "  abc", "abc"),
        ("j==", "  A\n    B", "  A\n  B"), ("gcc", "abc", "<!-- abc -->"),
        ("gcc", "<!-- abc -->", "abc"), ("gUiw", "café here", "CAFÉ here"),
        ("guu", "RiVER", "river"), ("g~~", "AbC", "aBc"),
        ("gqq", "one  two     three", "one two three"), ("gww", "word "*19, "word "*15+"word\nword word word")
    ]):
        case(f"format{i}", body, ["type "+keys, source(expected), "menu 54", source(body)])
prove(cases)
