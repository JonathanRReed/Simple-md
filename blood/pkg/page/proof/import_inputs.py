"""Functional checks for local import limits, ordinary filesystem types and document fidelity."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import threading
import time

from lxml import html

assert os.environ["MAC_SLOT_HELD"]
binary=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as work:
    home=Path(work).resolve()
    project=home/"project"
    folder=project/"docs"
    folder.mkdir(parents=True)
    (project/".git").mkdir()
    (project/".git/HEAD").write_text("ref: refs/heads/main\n")
    env=dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(project), SIMPLEMD_BLOOD_HOME=str(home/"profile"))
    note=folder/"trip.mdx"

    def check(label, imports, uses):
        body=imports+"\n\n# Outbound 🚊\n\n"+uses+"\n\nReturn **home**.\n"
        note.write_text(body)
        output=home/(label+".html")
        start=time.monotonic()
        subprocess.run([binary,"--headless-render",note,output,"--html"],env=env,check=True,timeout=20)
        elapsed=time.monotonic()-start
        assert note.read_bytes()==body.encode()
        a=html.parse(str(output)).xpath("//article")[0]
        assert not a.xpath(".//script|.//iframe|.//button|.//object")
        for e in a.xpath(".//details"):
            e.drop_tree()
        text=a.text_content()
        assert "Outbound 🚊" in text and "Return home." in text
        assert text.index("Outbound 🚊")<text.index("Return home.")
        assert "OUTSIDE_FIXTURE" not in text and "LARGE_FIXTURE" not in text
        print(label,len(body.encode()),round(elapsed,3),flush=True)
        return text

    (home/"outer.md").write_text("OUTSIDE_FIXTURE")
    (folder/"alias.md").symlink_to(home/"outer.md")
    (folder/"other").symlink_to(home,target_is_directory=True)
    (folder/"huge.md").write_text("LARGE_FIXTURE"*12000)
    (folder/"Summer.MD").write_text("Warm days")
    (folder/"a.mdx").write_text("import B from './b.mdx'\n\nNorth.\n\n<B />")
    (folder/"b.mdx").write_text("import A from './a.mdx'\n\nWest.\n\n<A />")
    names=["./alias.md","./other/outer.md","../../outer.md",str(home/"outer.md"),"./huge.md","./Summer.MD","./summer.md","./a.mdx"]
    if hasattr(os,"mkfifo"):
        os.mkfifo(folder/"updates.md")
        names.append("./updates.md")
    text=check("files","\n".join(f"import View{i} from '{path}'" for i,path in enumerate(names)),
               "\n\n".join(f"<View{i} />" for i in range(len(names))))
    assert "North." in text and "West." in text and "Warm days" in text
    if sys.platform=="linux":
        assert text.count("Warm days")==1 and "Missing summer.md" in text
    if hasattr(os,"mkfifo"):
        assert "Missing updates.md" in text

    text=check("example","","```mdx\nimport Trip from './Summer.MD'\n\n<Trip />\n```\n\n`<Trip />`")
    assert "Warm days" not in text and text.count("<Trip />")==2
    text=check("many","\n".join(f"import Page{i} from './Summer.MD'" for i in range(10000)),
               "\n\n".join(f"<Page{i} />" for i in range(40)))
    assert 0<text.count("Warm days")<=24

    current=folder/"current.md"
    draft=folder/"draft.md"
    versions=["Northbound "*3000,"Southbound "*3000]
    current.write_text(versions[0])
    stop=threading.Event()
    def publish():
        turn=0
        while not stop.is_set():
            turn=1-turn
            draft.write_text(versions[turn])
            draft.replace(current)
            stop.wait(.002)
    thread=threading.Thread(target=publish)
    thread.start()
    try:
        for i in range(6):
            text=check("update"+str(i),"import Trip from './current.md'","<Trip />")
            assert (text.count("Northbound"),text.count("Southbound")) in {(3000,0),(0,3000)}
    finally:
        stop.set()
        thread.join()

    # Self-import must be treated as a cycle, not rendered twice.
    text = check("self", "import Self from './trip.mdx'", "<Self />")
    assert text.count("Outbound 🚊") == 1 and "From trip.mdx" not in text

    # A nested empty .git directory must not let a note climb past it into an enclosing repo.
    nested = project / "nested"
    (nested / ".git").mkdir(parents=True)
    (project / "parent_secret.md").write_text("PARENT_REPO_SECRET")
    nested_note = nested / "doc.mdx"
    nested_note.write_text("import P from '../parent_secret.md'\n\n<P />\n")
    nested_out = home / "nested.html"
    subprocess.run([binary, "--headless-render", nested_note, nested_out, "--html"], env=env, check=True, timeout=20)
    assert "PARENT_REPO_SECRET" not in nested_out.read_text()

    # Exhausting remaining byte budget across multiple TypeScript candidates must not underflow.
    (project / "src/core").mkdir(parents=True, exist_ok=True)
    (project / "src/Alpha.ts").write_text("// filler\n" * 12000)
    (project / "src/core/Alpha.ts").write_text("/** Real doc. */\nexport class Alpha {}\n" + "// pad\n" * 12000)
    big_pad = folder / "pad.md"
    big_pad.write_text("word " * 20000)
    api_note = folder / "api_budget.mdx"
    api_note.write_text("\n".join(f"import P{i} from './pad.md'" for i in range(4)) + "\n\n" +
                        "\n\n".join(f"<P{i} />" for i in range(4)) + "\n\n" +
                        '<DocBlock canonicalReference="@local/pkg!Alpha:class" />\n')
    api_out = home / "api_budget.html"
    subprocess.run([binary, "--headless-render", api_note, api_out, "--html"], env=env, check=True, timeout=20)
    print("Source fidelity and import limits passed")

    # Exercise the same file service through the site alias. Try a new
    # inode or growth between checks. A rejected read is also valid.
    (folder/"middle").mkdir()
    (folder/"middle/alias").symlink_to(home, target_is_directory=True)
    (folder/"zero.ts").symlink_to("/dev/zero")
    (home/"outer.ts").write_text("OUTSIDE_FIXTURE")
    (folder/"large.ts").write_text("LARGE_FIXTURE"*12000)
    if hasattr(os,"mkfifo"):
        os.mkfifo(folder/"stream.ts")
    names=["middle/alias/outer.ts","zero.ts","stream.ts","large.ts","%2e%2e/outer.ts","%252e%252e/outer.ts"]
    text=check("loader","\n".join(f"import V{i} from '!!raw-loader!@site/docs/{path}'" for i,path in enumerate(names)),
               "\n\n".join(f"<Snippet source={{V{i}}} />" for i in range(len(names))))
    if sys.platform=="darwin":
        text=check("case","import Self from './TRIP.MDX'", "<Self />")
        assert text.count("Outbound 🚊")==1
    current=folder/"race.ts"
    current.write_text("Regular")
    stop.clear()
    def change():
        while not stop.is_set():
            draft.symlink_to(home/"outer.ts")
            draft.replace(current)
            stop.wait(.001)
            draft.write_text("Regular")
            draft.replace(current)
            with current.open("ab") as f:
                f.write(b"LARGE_FIXTURE"*12000)
            stop.wait(.001)
    thread=threading.Thread(target=change)
    thread.start()
    try:
        for n in range(8):
            check("swap"+str(n),"import Test from '!!raw-loader!@site/docs/race.ts'","<Snippet source={Test} />")
    finally:
        stop.set()
        thread.join()
