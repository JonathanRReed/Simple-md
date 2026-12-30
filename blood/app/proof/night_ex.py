"""Exercise commands through the Vim prompt, with one undo for each range edit."""
import os
import sys

from drive_cases import prove, source

cases = []
for mode in (51,59,84):
    start = [f"menu {mode}", "menu 167", "writing-select 0 0"]
    def ex(command):
        return ["type :"+command, "vim-mode :"+command, "key 13 0"]
    for i, (command, body, expected) in enumerate([
        ("%sort", "C\r\nA\r\nB\r\n", "A\r\nB\r\nC\r\n"),
        ("2,3sort!", "A\nB\nC", "A\nC\nB"),
        ("%s/c.t/dog/g", "cat cat\r\ncot", "dog dog\r\ndog"),
        ("1,2substitute/o/X/", "one\noo\none", "Xne\nXo\none"),
        ("g/cat/d", "cat\nant\ncat", "ant"), ("vglobal/cat/delete", "ant\ncat\nbee", "cat"),
        ("global/blue/s/sea/bay/g", "blue sea sea\nsea", "blue bay bay\nsea"),
        ("v/blue/s/sea/bay/", "blue sea\nsea", "blue sea\nbay"),
        ("2delete", "one\ntwo\nthree", "one\nthree"), ("1,3join", "a\r\nb\r\nc", "a b c"),
        ("normal x", "a猫", "猫"), ("set sw=3", "one", "   one"),
    ]):
        actions = start+ex(command)
        if command.startswith("set"): actions += ["type >>"]
        cases.append((f"ex{mode}-{i}", [body], actions+[source(expected)]+ex("undo")+[source(body)]+ex("redo")+[source(expected),"menu 167"]))
    cases.append((f"put{mode}", ["abc\ndef"], start+ex("yank")+ex("put")+[source("abc\nabc\ndef")]+
                  ex("startinsert")+["vim-mode INSERT","type X","key 27 0",source("abc\nXabc\ndef")]+ex("nohlsearch")+["menu 167"]))
    cases.append((f"bad{mode}",["first\nsecond"],start+ex("5,1delete")+["notice-is Invalid line range."]+
                  ex("%s/[/z/g")+["notice-is Invalid command or pattern.",source("first\nsecond"),"menu 167"]))
    cases.append((f"marks{mode}", ["abc def"], start+["type mawa","key 27 0"]+ex("marks")+
        ["notice-is a  1:1"]+ex("delmarks a")+["type `a","notice-is Mark a is unset."]+
        ex("marks")+["notice-is No marks.","type gg\"ayiw"]+ex("registers")+["notice-is a  abc","menu 167"]))
    cases.append((f"maps{mode}", ["abc def"],start+ex("nnoremap Q x")+["type Q",source("bc def")]+
        ex("nunmap Q")+["type Q",source("bc def")]+ex("vmap T d")+["type vlT",source(" def")]+
        ex("vmapclear")+["type vT",source(" def"),"menu 167"]))
# Windows has its own matcher, which refuses this pattern instead of running out of time.
if sys.platform!="win32" and not os.getenv("SIMPLEMD_WINE_CLI"):
    body="a"*40+"!"
    for i, command in enumerate(["s/(a+)+$/x/","g/(a+)+$/s/a/b/"]):
        cases.append((f"slow-{i}",[body],["menu 51","menu 167","writing-select 0 0","type :"+command,"key 13 0",
            "notice-is The search took too long. Try again.",source(body),"menu 167"]))
prove(cases)
