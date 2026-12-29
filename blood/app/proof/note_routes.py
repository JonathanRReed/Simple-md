"""Read ordinary links, switch tabs, and recheck project roots on the same rendered page."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import sys
import time

exe = Path(sys.argv[1]).resolve()
with TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    site = root/"site"
    notes = site/"notes"
    notes.mkdir(parents=True)
    alias = site/"alias"
    alias.symlink_to(notes)
    home = notes/"Index.md"
    home.write_text("# Index\n\n[License](LICENSE)\n\n[Sheet](sheet.csv)\n\n[Map](/map#harbor)")
    (notes/"LICENSE").write_text("Terms")
    (notes/"sheet.csv").write_text("Item,Price")
    suffix = "%" if (sys.platform == "win32" or os.getenv("SIMPLEMD_WINE_CLI")) else "?"
    code = "%25" if suffix=="%" else "%3F"
    peer = notes/f"Water #1{suffix}.md"
    peer.write_text("First\n\n" + "Along the coast.\n\n"*75 + "# Harbor\n\nBoats")
    (notes/"Copy.md").symlink_to(peer)
    (site/"src/pages").mkdir(parents=True)
    route = site/"src/pages/map.md"
    route.write_text(peer.read_text())
    (site/"Intro.md").write_text("Welcome")
    steps = root/"steps"
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu")
    def command(note,*actions):
        steps.write_text("\n".join([f"open {note}", *actions]))
        return [exe,"--headless-drive",steps]
    def drive(note,*actions):
        result = subprocess.run(command(note,*actions),capture_output=True,text=True,timeout=10,env=env)
        assert not result.returncode,(actions,result.stderr[-600:])

    url="https://example.invalid/".ljust(8192,"x")
    drive(home,"context-target follow "+url,"context-target blocked "+url+"x")
    drive(home,"at Sheet","click","notice-is Only Markdown files open here: sheet.csv",
          "at License","click","source-bytes Terms")
    drive(home,"context-target tab /LICENSE","source-bytes Terms")
    for folder in [notes,alias]:
        drive(folder/"Index.md",f"context-target tab Water%20%231{code}.md?layout=full#harbor",
              f"pane-path {folder/peer.name}","at Boats","menu 188","at License")
        drive(folder/"Index.md","context-target tab Copy.md#harbor",f"pane-path {folder/'Copy.md'}","at Boats")
    for first,second in [(peer,notes/"Copy.md"),(notes/"Copy.md",peer)]:
        drive(first,"pane-id 1",f"open {second}","pane-id 1")
    print("Sibling names, aliases, fragments, LICENSE and non-notes passed",flush=True)

    marker = site/"astro.config.mjs"
    marker.touch()
    drive(home,"context-target tab /map#harbor",f"pane-path {route}","at Boats")
    drive(home,"at Map","click",f"pane-path {route}","at Boats")
    ready = root/"ready.png"
    with subprocess.Popen(command(home,"context-target follow ../Intro.md","context-target follow /map",
        f"shot {ready}","wait-for-writer","context-target blocked ../Intro.md","context-target blocked /map"),
        stderr=subprocess.PIPE,env=env) as proc:
        until=time.monotonic()+6
        while not ready.exists():
            assert proc.poll() is None and time.monotonic()<until
            time.sleep(.01)
        marker.unlink()
        (root/".writer-done").touch()
        assert proc.wait(timeout=6)==0,proc.stderr.read()
    print("Astro routes and immediate marker removal passed")
