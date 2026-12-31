"""Keep all desktop services on the private side of the host boundary."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    note=root/"Ferry.md"
    note.write_text("North coast")
    steps=root/"steps"
    def drive(key,args,actions,config="",state="",login=False):
        profile=root/key
        profile.mkdir()
        (profile/"config").write_text("autosave=false\n"+config)
        (profile/"state").write_text(state)
        steps.write_text("\n".join(actions))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps,*args],env=dict(os.environ,
            SIMPLEMD_BLOOD_TEST_LOGIN="1" if login else "",SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),
            capture_output=True,text=True,timeout=15)
        assert not run.returncode,(key,run.stderr[-500:])
        assert note.read_text()=="North coast"
    for sub in ("one","two"):
        (root/sub/"draft").mkdir(parents=True)
        (root/sub/"draft"/"Plan.md").write_text(sub)
    state="".join(f"recent = 0 0 {root}/{sub}/draft/Plan.md\n" for sub in ("one","two"))
    win=sys.platform=="win32" or bool(os.getenv("SIMPLEMD_WINE_CLI"))
    linux=sys.platform=="linux" and not win
    # The headless host records the browser request without launching it.
    help_steps=["in-read","menu 331","clipboard-is open https://github.com/JonathanRReed/Simple-md/releases"]
    # A loose development binary on Mac or Linux has no package resources.
    if win or Path(sys.argv[1]).parent.name in ("MacOS","bin"):
        notices=Path(__file__).resolve().parents[2]/"THIRD-PARTY.txt"
        # Windows packages are built on Linux, even on a CRLF test checkout.
        size=len(notices.read_text(encoding="utf-8").encode("utf-8"))
        help_steps.extend(["menu 332",f"clipboard-is licenses {size}"])
    drive("help",[note],[*help_steps,"host-count 1","source-bytes North␠coast"])
    if sys.platform=="linux" or win:
        # Keep the Cocoa rows below. Check the menu actually offered by each port.
        tray=[
            "native-row 2 0 97 Settings…","native-row 2 1 2 New Window","native-row 2 2 3 New File","native-row 2 3 1 Open…",
            "native-row 3 2 8 Source","native-row 2 6 7 Quit SimpleMD Blood"]
        sep="\\" if win else "/"
        drive("menu",[],["native-menus",f"native-row 0 0 0 Plan.md · one{sep}draft",f"native-row 0 1 0 Plan.md · two{sep}draft",
            *tray,"native-row 4 1 0 Light",
            "login-state 0 0","menu 311","login-state 1 1","login-refuse 1","menu 311","login-state 1 2",
            "notice-is Could not change Launch at Login.","menu 25","native-row 4 2 0 Dark","login-state 1 2","login-refuse 0","menu 311","login-state 0 3",
            "background-notice 1 First","notice-is First","background-notice 0 Second","notice-is First",
            "menu 6","native-row 0 0 -1 No Recent Files","native-row 0 1 -1 Clear Recent"],
            "menu-bar-icon=true\nmode=source\nappearance=light\n",state)
    else:
        # Opening a document must populate both menus without an explicit refresh.
        drive("recents",[note],["in-read","native-row 0 0 0 Ferry.md","native-row 1 2 0 Ferry.md",
            "menu 6","native-row 0 0 -1 No Recent Files"])
        drive("menu",[],["native-menus","native-row 0 0 0 Plan.md · one/draft","native-row 0 1 0 Plan.md · two/draft",
            "native-row 1 0 2 New Window","native-row 1 2 0 Plan.md · one/draft","native-row 1 3 0 Plan.md · two/draft",
            "native-row 2 0 97 Settings…","native-row 2 2 3 New File","native-row 2 3 1 Open…",
            "native-row 3 2 8 Source","native-row 4 1 0 Light","native-row 2 8 311 Launch at Login","native-row 2 9 7 Quit SimpleMD Blood",
            "login-state 0 0","menu 311","login-state 1 1","login-refuse 1","menu 311","login-state 1 2",
            "notice-is Could not change Launch at Login.","native-row 2 8 311 Launch at Login (Change Failed)","menu 25","native-row 4 2 0 Dark","login-state 1 2","login-refuse 0","menu 311","login-state 0 3",
            "background-notice 1 First","notice-is First","background-notice 0 Second","notice-is First",
            "native-row 5 0 0 SimpleMD Blood Jonathan Ray Reed MIT License",
            "native-row 6 7 0 hide","native-row 6 5 0 show","native-row 6 3 0 show","native-row 6 0 0 show",
            "menu 6","native-row 0 0 -1 No Recent Files","native-row 0 2 -1 Clear Menu"],
            "menu-bar-icon=true\nmode=source\nappearance=light\n",state)
    drive("hidden",["--background"],["hidden-launch","reopen","welcome-action new"])
    drive("login",[],["hidden-launch","reopen","host-count 1"],login=True)
    drive("login-note",[note],["at North","host-count 1"],login=True)
    drive("again",[],["host-count 1","reopen new-window","host-count 2","reopen","host-count 2"])
    drive("visible",["--background",note],["at North","source-bytes North␠coast"])
    drive("new",["--new-window"],["welcome-action new","click","carets 0,0"])
    drive("context",[],[f"open {note}","in-read","at North","menu 5",f"clipboard-is reveal {note}","read-select 0 5","context-service 19","clipboard-is lookup North",
        "context-service 310",f"clipboard-is share {note}","menu 51","writing-select 0 5",
        "context-service 19","clipboard-is lookup North","type F","context-service 310",
        "clipboard-is lookup North","menu 54","context-service 310",f"clipboard-is share {note}"])
    print("Hidden launch, explicit document, new window, Look Up and clean-file Share passed")
