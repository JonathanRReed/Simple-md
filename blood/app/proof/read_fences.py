"""Check the reader's code runs in standalone HTML, including every 0.5 alias."""
from html import unescape
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
groups = """
javascript/js/cjs/mjs typescript/ts/cts/mts jsx tsx html css scss less json jsonc json5 xml/svg/rss/xsl/plist
vue svelte astro graphql/gql http shellscript/sh/bash/zsh/shell shellsession/console powershell/ps/ps1/pwsh bat/batch/cmd fish yaml/yml toml
ini/properties/cfg/conf dotenv/env docker/dockerfile hcl/tf/terraform nix nginx cmake make/makefile diff/patch python/py/py3/python3 rust/rs go
c/h cpp/c++/cc/cxx/hpp/hh csharp/cs/c# java kotlin/kt/kts swift objective-c/objc ruby/rb php zig lua elixir/ex/exs
erlang/erl haskell/hs ocaml/ml scala clojure/clj/cljs/cljc dart r julia/jl solidity/sol asm wasm/wat/wast groovy
perl/pl sql prisma proto/protobuf regexp/regex csv markdown/md mdx latex/tex typst/typ git-commit git-rebase log
""".split()
unknown = ["nonsense-lang", "emacs-lisp", "wolfram", '"><script>x']
names = [name for group in groups for name in group.split("/")] + unknown
sample = '''# Test
+added
-removed
$ echo 42
<a id="f">Test</a>
const n = 42
{"count": 1}
[INFO] done
GET / HTTP/1.1
pick abcdef1 comment
FROM alpine
name,value
a,123'''
# The original alias test uses a different line for each language. A single
# colored number in the shared sample would miss a broken shell prompt or patch.
examples = {
    "js": "const x = 1;", "py": "def f(x): return x + 1", "yml": "name: test",
    "rs": "fn main() {}", "bash": "echo hi", "patch": "+added\n-removed",
    "tf": 'resource "a" "b" {}', "console": "$ ls", "cmd": "echo hi", "typst": "#let x = 1",
}
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    note = base/"code.md"
    dest = base/"code.html"
    fences = [(name, sample) for name in names] + list(examples.items())
    note.write_text("\n".join(f"```{lang}\n{body}\n```\n" for lang, body in fences))
    subprocess.run([sys.argv[1],"--headless-render",note,dest,"--html"],check=True,timeout=10,
                   env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(base/"profile")))
    html = dest.read_text()
    assert "<script>" not in html
    blocks = re.findall(r"<pre><code[^>]*>(.*?)</code></pre>", html, re.S)
    assert len(blocks) == len(fences), len(blocks)
    colors = dict(zip(names, blocks))
    for name, body in colors.items():
        assert unescape(re.sub("<[^>]*>", "", body)) == sample, name
    for (name, code), body in zip(examples.items(), blocks[len(names):]):
        assert unescape(re.sub("<[^>]*>", "", body)) == code, name
        assert "color:rgb" in body, (name, body)
    assert all("<span" not in colors[name] for name in unknown)
    plain = [name for name in names if name not in unknown and "color:rgb" not in colors[name]]
    assert not plain, plain
    for group in groups:
        aliases = group.split("/")
        assert all(colors[name] == colors[aliases[0]] for name in aliases), group
    print(len(examples), "curated examples passed")
    print(len(groups), "languages,", len(names)-len(unknown), "fence names and plain fallback passed")
