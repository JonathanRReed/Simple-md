"""Check the actual accepted bytes and editor at CLI boundaries, in a private cwd."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
app=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()/"session-proof"
    home.mkdir()
    steps=home/"steps"
    profile=home/"profile"
    profile.mkdir()
    (profile/"config").write_text("autosave=false\nmode=live\n")
    env=dict(os.environ,HOME=str(home),SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_DRAW="cpu")
    def drive(actions,*args,data=b"",status=0):
        steps.write_text("\n".join(actions))
        with (home/"stdin").open("w+b") as stream:
            stream.write(data)
            stream.seek(0)
            p=subprocess.run([app,"--headless-drive",steps,*args],cwd=home,env=env,stdin=stream,
                             capture_output=True,text=True,timeout=25)
        assert p.returncode==status and "FAILED" not in p.stderr,p.stderr[-700:]
        return p.stderr
    def forget():
        """A killed or refused run keeps its text for the next start. Start the next case without it."""
        kept=list((home/".drafts").glob("draft-*.smd"))
        for draft in kept: draft.unlink()
        return len(kept)
    (home/"COMMIT_EDITMSG").write_text("Subject")
    drive(["commit-source","source-bytes Subject"],"COMMIT_EDITMSG")
    print("Commit message opened in Source.",flush=True)
    size=10*1024*1024
    line=b"abcdefghij"*10+b"\n\n"
    data=(line*(size//len(line)+1))[:size-4]+"🌙".encode()
    drive([f"input-equals {size}"],"-",data=data)
    forget()
    assert "10 MiB" in drive([],"-",data=data+b"!",status=1)
    assert "UTF-8" in drive([],"-",data=b"\xff",status=1)
    print("Exact ten MiB, overflow and invalid encoding passed.",flush=True)
    for cut in (0,1,2,3):
        limit=1024*1024
        data=data[:limit-cut]+"🌙".encode()+b"!"
        error=drive(["reader-idle",f"feed {limit-cut} 1","chunk-limit",f"input-equals {limit-cut}"],
                    "--follow","-",data=data,status=1)
        assert "1 MiB" in error
    print("Full-size read and all UTF-8 boundaries on stream overflow passed.",flush=True)
    print("Recovery copies kept from the overflowing streams:",forget(),flush=True)
    (home/"moon.png").write_bytes(Path("spikes/page/moon.png").read_bytes())
    body=b"<Tag />\n\n![Moon](moon.png)"
    log=drive(["say","no-image","stdin-location"],"--stdin-name","Note.mdx","-",data=body)
    assert "stdin [Note.mdx] mdx true" in log
    print("MDX stdin has no local resource root.")
