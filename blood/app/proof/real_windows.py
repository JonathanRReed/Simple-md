"""Exercise the downloaded app on GitHub's disposable macOS desktop only."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time

required = dict(GITHUB_ACTIONS="true", GITHUB_REF="refs/heads/blood", RUNNER_OS="macOS",
                BLOOD_RUNNER="github-hosted", GITHUB_JOB="macos-windows")
if sys.platform != "darwin" or any(os.getenv(k) != v for k, v in required.items()):
    raise SystemExit("Requires the macos-windows job on GitHub's Mac.")

proof = Path(__file__).resolve().parent
build = proof.parents[1]/"build"
app = build/"SimpleMD Blood.app"
exe = app/"Contents/MacOS/simplemd-blood"
out = build/"window-results"
out.mkdir(exist_ok=True)
if not exe.is_file() or (app/"Contents/PlugIns").exists():
    raise SystemExit("Expected the application without Finder extensions.")
failed = []


def wait_for(proc, log, text):
    until = time.monotonic()+10
    while text not in log.read_text(errors="replace"):
        if proc.poll() is not None or time.monotonic() > until:
            raise RuntimeError("Missing "+text)
        time.sleep(.05)


def launch(case, root, library):
    # XDG isolates the profile without turning off the real per-user
    # window port. The edit guard keeps login/default-app services off.
    profile = root/"simplemd-blood"
    profile.mkdir(parents=True)
    config = "autosave=false\nmenu-bar-icon=true\nui-motion=off\n"
    if case == "settings":
        config += "unknown-setting=true\n"
    (profile/"config").write_text(config)
    note = root/"Pier.md"
    note.write_text("# Pier\n\nThe ferry leaves at noon.")
    shots = out/case
    shots.mkdir(exist_ok=True)
    log = shots/"app.log"
    env = dict(os.environ, XDG_CONFIG_HOME=str(root), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu")
    env.pop("SIMPLEMD_BLOOD_HOME", None)
    args = [exe, "--background"]
    if case != "background":
        args.append(note)
    child = dict(env, BLOOD_WINDOW_CASE=case, BLOOD_WINDOW_SHOTS=str(shots),
                 DYLD_INSERT_LIBRARIES=str(library))
    with log.open("wb") as output, subprocess.Popen(args, env=child, cwd=root,
            stdout=output, stderr=subprocess.STDOUT) as proc:
        try:
            if case == "background":
                wait_for(proc, log, "hidden and accessory")
                # LaunchServices supplies an empty app launch, whereas
                # running the executable without arguments prints CLI help.
                subprocess.run(["open", "-n", "-W", "--env", "XDG_CONFIG_HOME="+str(root),
                                "--env", "SIMPLEMD_BLOOD_EDIT_ONLY="+str(root), app],
                               env=env, check=True, timeout=8)
                wait_for(proc, log, "second launch revealed first process")
                subprocess.run([exe, "--new-window"], cwd=root, env=env, timeout=8, check=True)
                wait_for(proc, log, "last window closed")
            code = proc.wait(timeout=30)
            marker = "status quit dispatched" if case == "background" else case+" passed"
            if code or marker not in log.read_text(errors="replace"):
                raise RuntimeError(f"exit {code}, expected {marker}")
        finally:
            if proc.poll() is None:
                proc.kill()
            print(log.read_text(errors="replace")[-3000:])


with tempfile.TemporaryDirectory(dir=os.environ["RUNNER_TEMP"]) as tmp:
    root = Path(tmp).resolve()
    library = root/"windows.dylib"
    subprocess.run(["clang", "-dynamiclib", "-fobjc-arc", "-framework", "Cocoa",
                    proof/"real_windows.m", "-o", library], check=True)
    # A blocked native menu must not hide the result of another dismissal
    # method or prevent the other format from reaching its own save panel.
    for case in ("settings", "menu-aa-escape", "menu-aa-outside", "menu-layout-escape",
                 "menu-layout-outside", "export-html", "export-pdf", "editing", "background"):
        print("Testing", case)
        try:
            launch(case, root/case, library)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            print(case, exc)
            failed.append(case)
    for name in ("settings_panel", "settings_controls", "tab_input", "contrast_chrome"):
        try:
            subprocess.run(["clang", "-fobjc-arc", "-framework", "Cocoa", "-framework", "CoreText",
                            proof/(name+".m"), "-o", root/name], check=True)
            subprocess.run([root/name], check=True, timeout=15)
        except (OSError, subprocess.SubprocessError) as exc:
            print(name, exc)
            failed.append(name)
if failed:
    raise SystemExit("Failed checks: "+", ".join(failed))
