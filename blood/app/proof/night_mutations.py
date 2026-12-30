"""Mutate one command or event at a time in a disposable app/alone mirror.

Run under mac-slot after app/alone build. Record each activated mutation separately
so a proof that never reaches the code under test cannot get credit for killing it.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from instrument import candidate

ROOT = Path(__file__).resolve().parents[2]
PROOFS = ROOT / "app/proof"
# ID, original proof, omitted menu command or event at production dispatch.
CASES = """
A11Y-15 daily_palette 35
CFG-114 daily_zoom 20
CLIP-02 clipboard_parity 12
CLIP-21 clipboard_parity 162
FIND-22 find_read spaces
FIND-23 find_read esc
FIND-31 daily_navigation 31
FIND-32 find_highlights highlight
FIND-37 find_board board
FMT-68 tables header
FMT-13 tables enter
FMT-28 blocks 155
FMT-05 inline bracket
FMT-65 tables 135
FMT-82 daily_tasks 67
FMT-25 gap_keys shortcut146
FMT-07 tables tab
FMT-36 tables 132
FMT-107 daily_lines 154
FMT-104 inline 54
FMT-34 tables 130
FMT-53 blocks unfence
FMT-50 inline empty
FMT-21 gap_keys shortcut149
FMT-46 tables 69
FMT-61 daily_commands 144
FMT-35 tables 131
FMT-85 daily_tasks nested
FMT-117 blocks 157
FMT-23 gap_keys shortcut151
LIVE-07 daily_clicks cmdclick
LIVE-08 daily_images optclick
NAV-51 daily_destinations 30
READ-104 reader_keys click
READ-30 reader_keys zero
READ-25 daily_images image
READ-37 reader_keys focus
READ-40 reader_keys note
READ-103 daily_navigation 89
SIDE-07 side_keys home
SIDE-08 daily_panes 48
SRC-55 selection_keys 195
SRC-30 source_keys selected
TAB-15 daily_sidebar cancel
TAB-26 tab_panes 193
VIM-04 daily_mac_keys insert
VIM-05 daily_commands vim
VIM-12 daily_display motion
"""
EVENTS = {
    "spaces": "d.panes[k].find.focus && d.panes[k].find.query.ends_with(\" \") && ev.kind==8 && ev.b==32",
    "enter": "ev.kind==7 && ev.a==13 && ev.mods==0",
    "tab": "ev.kind==7 && ev.a==9",
    "optclick": "ev.kind==4 && ev.mods&4!=0 && d.panes[k].editor.live",
    "click": "ev.kind==4 && d.panes[k].picker.kind==PICTURE",
    "zero": "ev.kind==7 && ev.a==48 && d.panes[k].picker.kind==PICTURE",
    "image": "ev.kind==7 && ev.a==13 && ev.mods==0",
    "focus": "ev.kind==7 && ev.a==9 && !d.panes[k].find.open",
    "note": "ev.kind==7 && ev.a==13 && d.panes[k].note.number!=0",
    "home": "ev.kind==7 && ev.a==63273 && d.panes[k].divider_focus",
    "cancel": "ev.kind==7 && ev.a==27 && d.panes[k].resizing_side",
    "insert": "ev.kind==7 && ev.a==9 && d.panes[k].editor.vim.enabled && d.panes[k].editor.vim.mode==.Insert",
    "vim": "ev.kind==7 && ev.a==27 && d.panes[k].editor.vim.enabled",
    "motion": "ev.kind==8 && ev.b==106 && d.panes[k].editor.vim.enabled",
}
EDITS = {
    "bracket": 'tag==LINK && source_string(s.text(),a,b).contains("]")',
    "header": "tag==130 && a<6",
    "unfence": 'tag==CODE && source_string(s.text(),0,s.text().len()).starts_with("```")',
    "empty": "tag==BOLD && a==b",
    "nested": "tag==TASK && a>0",
}
GROUPS = ("inline", "blocks", "tables")
rows = [line.split() for line in CASES.strip().splitlines()]


def mutate(stage):
    def patch(file, old, new):
        path = stage / "app" / file
        text = path.read_bytes().decode()
        assert old in text, old
        path.write_bytes(text.replace(old, new, 1).encode())

    # Only the UI package can call its exported input-method callback.
    with (stage/"pkg/ui/mac/client.blood").open("a") as client:
        client.write("""
pub fn night_request(id:u64, op:u64, count:u64, value:str) -> bool needs { ui.MacTextHost } {
    let buf=Vec.filled<f32>(4,0.0)
    let out=buf.items.slice_mut(0,4)
    return mac_request(id,op,MAC_NONE,0,count,0,count,std.bytes.of_str(value),[],mut out)==1
}
""")
    patch("drive.blood", '        "client-insert" | "insert-and-click" => {', """
        "night-mark" | "night-cancel" | "night-commit" => {
            let id=d.panes[k].editor.client
            if id==0 || !d.office.headless { return false }
            let op=if what=="night-mark" { 2u64 } else if what=="night-cancel" { 3u64 } else { 1u64 }
            let count=ui.edit_utf16(rest,0,rest.len(),rest.len()).to_u64()
            return ui.night_request(id,op,count,rest)
        }
        "client-insert" | "insert-and-click" => {""")
    patch("native.blood", "pub extern service Mac {", 'pub extern service Mac {\n    fn broken(n:u32) -> u32 = "sm_broken"')
    patch("native/app.m", "void sm_item(", r"""
uint32_t sm_broken(uint32_t n) {
    const char *choice=getenv("NIGHT_FAULT");
    if (!choice || (uint32_t)atoi(choice)!=n) return 0;
    const char *mark=getenv("NIGHT_HIT");
    if (mark) { FILE *out=fopen(mark,"a"); if (out) fclose(out); }
    return 1;
}
void sm_item(""")
    command, event, edit, shortcut = [], [], [], []
    for i, (_, _, what) in enumerate(rows, 1):
        def skip(condition):
            return f"    if {condition} && Mac.broken({i})!=0 {{ return }}\n"
        if what.isdigit():
            command.append(skip(f"tag=={what}"))
        elif what in EVENTS:
            event.append(skip(EVENTS[what]))
        elif what.startswith("shortcut"):
            shortcut.append(skip(f"tag=={what[8:]}"))
        elif what == "highlight":
            patch("../pkg/page/page.blood","pub struct Page {","pub struct Page {\n    pub omit_other_hits: bool = false")
            patch("../pkg/page/paint.blood","let now = k == p.match_now",
                  "let now = k == p.match_now\n        if !now && p.omit_other_hits { continue }")
            command.append(f"    if tag==FIND && !d.panes[k].split.right.is_empty() && Mac.broken({i})!=0 {{ d.panes[k].split.right[0].omit_other_hits=true }}\n")
        elif what == "esc":
            event.append(f"    if ev.kind==7 && ev.a==27 && d.panes[k].find.focus && Mac.broken({i})!=0 {{ d.panes[k].close_find(); d.panes[k].find.focus=true; return }}\n")
        elif what == "cmdclick":
            line = "                if note==0 {\n                    d.panes[k].follow"
            patch("input.blood", line, f"                if note!=0 && Mac.broken({i})!=0 {{ return }}\n"+line)
        elif what == "board":
            patch("native/find.inc", "if (!value.length || value.length>65536)",
                  f"extern uint32_t sm_broken(uint32_t); if (value.length>65536 && sm_broken({i})) [findBoard() clearContents];\n        if (!value.length || value.length>65536)")
        elif what == "selected":
            patch("typing.blood", "if (key==9 || key==13) && !cmd",
                  f"if key==9 && head!=sel.anchor && p.editor.omit_tab {{ return }}\n    if (key==9 || key==13) && !cmd")
            patch("editor.blood","struct Editor {","struct Editor {\n    omit_tab: bool = false")
            event.append(f"    if ev.kind==7 && ev.a==9 && Mac.broken({i})!=0 {{ d.panes[k].editor.omit_tab=true }}\n")
        else:
            edit.append(skip(EDITS[what]))
    line = "    if ev.kind==4 || ev.kind==7 { d.panes[k].task_focus=0 }"
    patch("input.blood", line, "".join(event)+line)
    line = "        if d.panel_command(k,papers,tag)"
    patch("input.blood", line, "".join(command)+line)
    line = "    if tag==FIND_SELECTED {"
    patch("typing.blood", line, "".join(edit)+line)
    # Headless hardware-key events go through physical_command. Suppress
    # its result only here so menu commands still work in the same build.
    line = "        let tag=physical_command(ev.b,ev.mods)\n"
    patch("input.blood", line, line+"".join(shortcut))


def run(stage, exe, index):
    key, name, what = rows[index-1]
    path = stage / key
    path.unlink(missing_ok=True)
    env = dict(os.environ, NIGHT_FAULT=str(index), NIGHT_HIT=str(path))
    cmd = [sys.executable, "-B", PROOFS/(name+".py"), exe]
    if name in GROUPS:
        cmd = [sys.executable, "-B", Path(__file__).resolve(), exe, "--group", name]
    log = stage / (key+".txt")
    with log.open("wb") as f:
        result = subprocess.run(cmd, stdout=f, stderr=f, env=env, timeout=150)
    output = log.read_text(errors="replace")
    failed = next((s for s in output.splitlines() if "FAILED " in s or "First frame failed" in s), "")
    print(key, name, what, "hit" if path.exists() else "unreached", result.returncode,
          (failed or output.strip().splitlines()[-1])[:180], flush=True)
    if what.startswith("shortcut"):
        expected = {"FMT-21": "###␠Ferry", "FMT-23": "#####␠Ferry", "FMT-25": "Ferry"}
        assert failed.endswith("FAILED source-bytes " + expected[key]), (key, output)
    return path.exists() and result.returncode != 0


if __name__ == "__main__":
    assert os.environ.get("MAC_SLOT_HELD")
    if "--group" in sys.argv:
        # Use the original fixtures and byte assertions. Stop after the first
        # failed exercise, without repeating the proof's own negative control.
        import writing_parity
        for case in getattr(writing_parity, sys.argv[3])():
            status, output = writing_parity.exercise(*case)
            if status:
                print(repr(case), output)
                sys.exit(status)
        assert "case" in locals()
        print("All fixtures passed")
        sys.exit(0)
    cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT", Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
    mirror = cache/hashlib.sha1(str(ROOT/"app").encode()).hexdigest()[:12]
    with candidate(mirror) as stage:
        mutate(stage)
        exe = ROOT/"build/night/mutant"
        exe.parent.mkdir(exist_ok=True)
        subprocess.run([ROOT/"bloodw","build","app.main","--release","-o",exe], cwd=stage, check=True)
        if "--build" not in sys.argv:
            subprocess.run([sys.executable, "-B", PROOFS/"gap_keys.py", exe], check=True)
            with ThreadPoolExecutor(max_workers=2) as pool:
                caught = list(pool.map(lambda i: run(stage, exe, i), range(1,len(rows)+1)))
            print(f"Reached and caught {sum(caught)} of {len(rows)} mutations")
            assert all(caught), [row[0] for row, ok in zip(rows, caught) if not ok]
