"""Headless. Use only generated notes, a failed local index and synthetic Spotlight paths."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from PIL import Image, ImageChops

assert os.environ["MAC_SLOT_HELD"]
# Outside this checkout. Otherwise Git finds this repository, where the build folder is ignored.
with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
    root = Path(tmp).resolve()/"session-proof"
    repo = root/"Project"
    repo.mkdir(parents=True)
    (repo/".git").mkdir()  # Deliberately empty. ls-files fails, so the folder is the fallback.
    for name in ("A.md","B.txt","C.md","Last.txt"):
        (repo/name).write_text(name)
    steps = root/"steps"

    def run(name, actions, everywhere=False):
        home=root/name
        home.mkdir()
        (home/"config").write_text("autosave=false\nui-motion=off\nappearance=light\n"+
            ("open-quickly-scope=everywhere\n" if everywhere else ""))
        (home/"state").write_text("window = 0 0 860 500\n")
        steps.write_text("\n".join(actions))
        env=dict(os.environ, HOME=str(root), SIMPLEMD_BLOOD_HOME=str(home),
            SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu",
            SIMPLEMD_BLOOD_TEST_SPOTLIGHT=str(root/"Missing.md")+"\n")
        result=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=18)
        assert not result.returncode,(name,result.stderr[-500:])

    # B.txt sorts between the two Markdown documents. Last.txt sorts after both.
    for name,prev,nxt in (("B.txt","A.md","C.md"),("Last.txt","C.md","A.md")):
        for tag,expected in ((181,nxt),(182,prev)):
            run(name+str(tag),[f"open {repo/name}",f"menu {tag}","source-bytes "+expected])
    run("wrap",[f"open {repo/'A.md'}","menu 182","source-bytes C.md","menu 181","source-bytes A.md"])
    print("Previous and Next use the insertion point and wrap in a complete list",flush=True)

    run("fallback",[f"open {repo/'A.md'}","menu 35","type .md","choices A.md|C.md",
        "picker-row C.md","click","source-bytes C.md"])
    run("missing",[f"open {repo/'C.md'}","menu 35","type Missing","choices Missing.md",
        "key 13 0","open-failure OK","click","source-bytes C.md"],True)
    print("Local choices survived index failure. Click opened the file and a missing result reported failure.",flush=True)

    prefix="North"+"i"*25
    suffix="l"*31+"South"
    folder=repo/(prefix+"middle"+suffix)
    folder.mkdir()
    (folder/"Boat.md").write_text("Trip")
    label=prefix+"…"+suffix
    actions=[f"open {repo/'A.md'}"]
    for word in ("Boat","North","South"):
        actions+=["menu 35","type "+word,"choices Boat.md","hints "+label,"picker-label "+label,
                  f"shot {root}/{word}.png","key 27 0"]
    run("long",actions)
    def parent(word):
        return Image.open(root/(word+".png")).convert("RGB").crop((700,246,1408,310))
    # Highlighting North makes the label wider. The final unhighlighted
    # letter of South must still have its full width.
    def last_letter(word):
        text=parent(word).crop((590,20,708,46))
        ink=ImageChops.difference(text,Image.new("RGB",text.size,text.getpixel((0,0))))
        end=ink.getbbox()[2]
        start=end
        while start and ink.crop((start-1,0,start,ink.height)).getbbox():
            start-=1
        return end-start
    assert last_letter("North")>=last_letter("Boat")>0, (last_letter("North"),last_letter("Boat"))
    plain=parent("Boat")
    a=ImageChops.difference(plain,parent("North")).getbbox()
    b=ImageChops.difference(plain,parent("South")).getbbox()
    assert a and b and b[0]-a[0]>260 and b[2]>670,(a,b)
    print("Both ends of a long project label remain visible and match independently",a,b)

    for how,action in (("return",["key 13 0"]),("click",["to 50 96","click"])):
        run(how,[f"open {repo/'A.md'}","menu 194","sidebar 180","to 22 56","click",
            "type Boat","picker-query Boat","choices Search all notes","menu 13","to 22 56","click",
            "type .md","picker-query Boat.md","sidebar 180","choices Search all notes",
            "picker-label Search all notes",*action,"picker-query Boat.md","choices Boat.md",
            "key 13 0","source-bytes Trip"])
    run("filter",[f"open {repo/'A.md'}","menu 194","type A.mdZ","choices Search all notes",
        "key 127 0","choices A.md","info-lacks Search all notes","key 13 0","source-bytes A.md"])
    print("The tab filter keeps focus. Return and click search all notes only on a miss.")
