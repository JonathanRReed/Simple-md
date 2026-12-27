"""The headless driver keeps its own clipboard. No system pasteboard access."""
from writing_parity import main, BOM, state, run


def paste():
    for mode in (51,59):
        base = "https://example.test"
        for path, escaped in [("/notes","/notes"),("/a_(b)","/a_(b)"),("/a(b",None),("/a)b",None),
                              ("/<a(b","/<a\\(b"),("/a(b<c>","/a\\(b<c>"),("/a)b(c",None)]:
            url = base+path
            dest = "<"+url+">" if escaped is None else base+escaped
            yield BOM+"«a]b»\r\nnext\rlast\n", ["private-paste "+url,"menu 12"], BOM+"[a\\]b](«"+dest+"»)\r\nnext\rlast\n","md",mode
        url = base+"/a_(b)?q=1&x=2#frag"
        for label, escaped in [("plain", "plain"), ("[balanced] pair", "[balanced] pair"),
                               (r"kept \] escape", r"kept \] escape"), ("a]b[c", r"a\]b\[c"),
                               ("tail\\", "tail\\\\")]:
            yield "«"+label+"»", ["private-paste "+url, "menu 12"], "["+escaped+"](«"+url+"»)","md",mode
        yield "«code `]`»",64,"[code `]`](«url»)","md",mode
        yield "a«bb»c", ["private-paste two words","menu 12"],"atwo words«»c","md",mode
        yield "a«bb»c", ["private-paste "+base,"menu 162"],"a"+base+"«»c","md",mode
        yield "aa«»bb\r\nend", ["private-paste A␉B␊猫␉","menu 72"],"aa\r\n\r\n| A | B |\r\n| --- | --- |\r\n| 猫 |  |\r\n\r\n«»bb\r\nend","md",mode
    for raw, ext in [('```js\nconst url = "«old»";\n```',"md"), ("Use `«old»` here","md"),
                     ("[label](https://«old».test)","md"),("---\ntitle: «old»\n---\nText","md"),
                     ('<Card title="«old»" />',"mdx"),("Value {«old»}","mdx"),('import «old» from "module"',"mdx")]:
        yield raw,["private-paste "+base,"menu 12"],raw.replace("«old»",base+"«»"),ext


def copy():
    for before, source, body in [
        ("«»One **two**","One **two**","One <strong>two</strong>"),
        ("One «**two**»","**two**","<strong>two</strong>"),
        ("«»[local](file:///private/path)","[local](file:///private/path)","local"),
    ]:
        raw, select, unchanged = state(before)
        for tag, expected in [(11,source),(122,"<article><p>"+body+"</p></article>")]:
            for command in [f"menu {tag}", "menu 13"]:
                rc, out = run(raw,[select,command,"say"])
                assert rc == 0 and " copied [" in out, out
                copied = out.split(" copied [")[-1].split("] hover [")[0]
                assert (copied==expected)==command.startswith(f"menu {tag}"), (before, command, copied, expected)
            assert run(raw,[select,f"menu {tag}",unchanged])[0]==0
    print("6 copy cases and 6 omitted copies passed")


if __name__=="__main__":
    main([paste])
    copy()
