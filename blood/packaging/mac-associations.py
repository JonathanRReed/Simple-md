"""Disposable GitHub runner only. Measure Launch Services before changing any shipped declarations."""
from collections import defaultdict
from copy import deepcopy
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time
import traceback
import zipfile

from neighbor import cleanup_stack, mac_fixture, old_id, new_id

REGISTER = "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"
ARCHIVE = Path("build/SimpleMD-Blood-macOS-arm64.zip").resolve()
CONTROL = "org.example.simplemd-handler-control"
APPS = Path.home()/"Applications"
SUFFIXES = ["md", "markdown", "mdown", "mkd", "mdx"]


def run(*args, timeout=40, **kwargs):
    return sp.run(args, check=True, timeout=timeout, **kwargs)


def records(ids):
    # A bundle record can contain inline claims or refer to separate records
    # by numeric ID. Never print the unfiltered database or other bundles.
    text = run(REGISTER, "-dump", stdout=sp.PIPE, stderr=sp.DEVNULL).stdout.decode(errors="replace")
    blocks = re.split(r"(?mi)^[ \t]*-{12,}[ \t]*$|(?=^[ \t]*(?:bundle|claim)\s+id:)", text)
    refs = {}
    claims = []
    found = set()
    for block in blocks:
        if not re.search(r"(?im)^\s*(?:bundle|claim)\s+id:", block):
            continue
        fields = defaultdict(list)
        for line in block.splitlines():
            label, sep, value = line.partition(":")
            key = " ".join(label.lower().split())
            if sep and key in {"bundle id", "identifier", "bundle identifier", "bundle flags",
                               "path", "claimed utis", "claims", "claim id", "bundle", "rank",
                               "flags", "claim flags", "roles", "bindings", "content types"}:
                fields[key].append(value.strip())
        if fields.get("claim id"):
            claims.append(fields)
            continue
        for key in ("identifier", "bundle identifier"):
            for identifier in fields.get(key, []):
                name = identifier.split(" ", 1)[0].strip('"')
                if name not in ids:
                    continue
                found.add(name)
                for value in fields.get("bundle id", []):
                    for token in re.findall(r"0x[\da-f]+|^\d+", value.lower()):
                        refs[int(token, 16 if token.startswith("0x") else 10)] = name
                print("LS bundle", name, dict(fields))
    for fields in claims:
        for token in re.findall(r"0x[\da-f]+|^\d+", " ".join(fields["bundle"]).lower()):
            owner = refs.get(int(token, 16 if token.startswith("0x") else 10))
            if owner:
                print("LS claim", owner, dict(fields))
                break
    for missing in sorted(set(ids)-found):
        print("LS bundle record not found:", missing)


def declarations(info, variant):
    # Change test copies only. Always start with the actual ZIP's declarations.
    info = deepcopy(info)
    main, extra = info["CFBundleDocumentTypes"]
    for change in variant.split("+"):
        if change == "no-imports":
            info.pop("UTImportedTypeDeclarations")
        elif change in ("no-md-import", "no-mdx-import"):
            skip = "net.daringfireball.markdown" if change=="no-md-import" else "com.jonathanreed.simplemd.mdx"
            info["UTImportedTypeDeclarations"] = [
                t for t in info["UTImportedTypeDeclarations"] if t["UTTypeIdentifier"]!=skip]
        elif change == "content-only":
            main.pop("CFBundleTypeExtensions")
        elif change == "extensions-only":
            main.pop("LSItemContentTypes")
        elif change == "no-extra":
            info["CFBundleDocumentTypes"] = [main]
        elif change == "none":
            for doc in info["CFBundleDocumentTypes"]:
                doc["LSHandlerRank"] = "None"
        elif change == "extra-none":
            extra["LSHandlerRank"] = "None"
        elif change != "packaged":
            raise ValueError(change)
    return info


def prepare(root, packaged, kind, variant):
    if kind=="Blood" and variant=="packaged":
        return ARCHIVE
    stage = root/"stage"
    stage.mkdir()
    info = declarations(packaged, variant)
    if kind=="Blood":
        run("ditto", "-x", "-k", ARCHIVE, stage)
        bundle = stage/"SimpleMD Blood.app"
    else:
        # Same document claims, unrelated identity, tiny AppKit executable.
        # No document actions, default-app calls or SimpleMD libraries.
        bundle = stage/"Neutral Reader.app"
        binary = bundle/"Contents/MacOS/Neutral"
        binary.parent.mkdir(parents=True)
        info.update(CFBundleName="Neutral Reader", CFBundleDisplayName="Neutral Reader",
                    CFBundleExecutable="Neutral", CFBundleIdentifier=CONTROL)
        info.pop("CFBundleURLTypes")
        info.pop("CFBundleIconFile")
        run("xcrun", "clang", "-arch", "arm64", "-framework", "AppKit",
            "-fobjc-arc", "packaging/neutral.m", "-o", binary)
    (bundle/"Contents/Info.plist").write_bytes(plistlib.dumps(info))
    run("codesign", "--force", "--sign", "-", bundle)
    run("codesign", "--verify", "--deep", "--strict", bundle)
    archive = root/"trial.zip"
    run("ditto", "-c", "-k", "--keepParent", bundle, archive)
    return archive


def observe(probe, note, old, app, label, choose=False):
    data = run(probe, note, old, app, "choose" if choose else "snapshot", stdout=sp.PIPE, timeout=70)
    rows = json.loads(data.stdout)
    print(f"  {label}")
    for ext in SUFFIXES:
        row = rows[ext]
        print(f"    .{ext} {row['type']} default={row['default']} first3={row['choices']} "
              f"old={row['old']} candidate={row['new']}", row["request"] if choose else "")
    return rows


def launch(app, root, mode, kind):
    log = root/(mode+".log")
    log.touch()
    env = {"SIMPLEMD_BLOOD_HOME": str(root/"profile"), "SIMPLEMD_BLOOD_EDIT_ONLY": str(root)}
    args = ["--window-drive", root/"steps"]
    if mode=="open":
        run("/usr/bin/open", "-n", "-W", "-a", app, "--stderr", log,
            "--env", "SIMPLEMD_BLOOD_HOME="+env["SIMPLEMD_BLOOD_HOME"],
            "--env", "SIMPLEMD_BLOOD_EDIT_ONLY="+env["SIMPLEMD_BLOOD_EDIT_ONLY"], "--args", *args)
    else:
        with log.open("wb") as output:
            run(root/"bin/simplemd-blood", *args, "--wait", root/"Note.md",
                stderr=output, env=dict(os.environ, **env))
    report = log.read_text(errors="replace")
    marker = "windows " if kind=="Blood" else "neutral launched"
    if marker not in report or "FAILED" in report:
        raise RuntimeError(f"{mode} did not complete the launch fixture: {report[-500:]}")


def trial(probe, packaged, kind, rank, variant, route, chosen=False):
    label = f"{kind} old={rank} variant={variant} route={route} chosen={chosen}"
    print("\n===", label, "===")
    with cleanup_stack() as clean:
        root = Path(clean.enter_context(tempfile.TemporaryDirectory())).resolve()
        install = Path(clean.enter_context(tempfile.TemporaryDirectory(dir=APPS,prefix="Handler trial ")))
        old = install/"SimpleMD.app"
        app = install/("SimpleMD Blood.app" if kind=="Blood" else "Neutral Reader.app")
        (root/"bin").mkdir()
        (root/"profile").mkdir()
        (root/"steps").write_text("say\nmenu 7\nquit?\n")
        note = root/"Note.md"
        note.write_text("Ferry")
        archive = prepare(root,packaged,kind,variant)
        mac_fixture(old, True, rank)
        run(REGISTER,"-f",old)
        clean.callback(run,REGISTER,"-u",old)
        time.sleep(.25)
        def read(stage):
            return observe(probe,note,old,app,stage)
        before = read("old registered")
        if not all(row["old"] for row in before.values()):
            time.sleep(2)
            before = read("old registration settled")
        if not all(row["old"] and not row["new"] and row["default"]!="(none)" for row in before.values()):
            raise RuntimeError("Missing original handler or contaminated baseline")
        confirmed = []
        if chosen:
            reply = observe(probe,note,old,app,"NSWorkspace selection",choose=True)
            before = read("fresh process after selection")
            confirmed = [ext for ext in SUFFIXES if reply[ext]["request"]=="accepted"
                         and before[ext]["default"]==str(old)]
            unconfirmed = sorted(set(SUFFIXES)-set(confirmed))
            print("Confirmed explicit choices:",confirmed)
            if unconfirmed:
                print("::warning::NSWorkspace did not confirm SimpleMD for", unconfirmed)
        baseline = {ext: row["default"] for ext,row in before.items()}
        run("ditto","-x","-k",archive,install)
        # Unpacked-only trials may never acquire a registration.
        def remove():
            if app.exists():
                unreg = sp.run([REGISTER,"-u",app],timeout=30,check=False)
                print("Unregister exit", unreg.returncode)
                shutil.rmtree(app)
        clean.callback(remove)
        info = plistlib.loads((app/"Contents/Info.plist").read_bytes())
        print("Installed", info["CFBundleIdentifier"], "claims", info["CFBundleDocumentTypes"],
              "imports", [x["UTTypeIdentifier"] for x in info.get("UTImportedTypeDeclarations",[])])
        actions = ["unpacked"]
        if route=="sequence":
            actions += ["install-command","version","command","register","open"]
        elif route!="unpacked":
            actions.append(route)
        changes = {}
        missing = {}
        selected_changes = set()
        command = root/"bin/simplemd-blood"
        binary = app/"Contents/MacOS"/info["CFBundleExecutable"]
        def perform(action):
            if action=="register":
                run(REGISTER,"-f",app)
            elif action=="install-command":
                run(binary,"--install-command",command.parent,
                    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
                assert command.samefile(binary)
            elif action=="version":
                run(command,"--version")
            elif action in ("command","open"):
                if action=="command" and not command.exists():
                    # Direct command case: no prior --install-command invocation.
                    command.symlink_to(binary)
                launch(app,root,action,kind)

        failures = []
        for action in actions:
            try:
                perform(action)
            except (OSError, sp.SubprocessError, RuntimeError, AssertionError) as error:
                # A failed launch can still register the app. Keep its observations.
                failures.append((action,str(error)))
                print("Action failed",action,error)
            time.sleep(1 if route=="unpacked" else .25)
            rows = read(action)
            changed = [ext for ext,row in rows.items() if row["default"]!=baseline[ext]]
            if changed:
                changes[action] = changed
                selected_changes.update(set(confirmed).intersection(changed))
            absent = [ext for ext,row in rows.items() if not row["old"] or not row["new"]]
            if absent:
                missing[action] = absent
        try:
            records([old_id,info["CFBundleIdentifier"]])
        except (OSError,sp.SubprocessError) as error:
            failures.append(("dump",str(error)))
        remove()
        time.sleep(.25)
        after = read("after removal")
        if any(row["new"] for row in after.values()):
            time.sleep(2)
            after = read("removal settled")
        if any(row["new"] or not row["old"] for row in after.values()):
            failures.append(("cleanup","unexpected Open With choices after removal"))
        changed = [ext for ext,row in after.items() if row["default"]!=baseline[ext]]
        if changed:
            changes["removal"] = changed
            selected_changes.update(set(confirmed).intersection(changed))
        print("RESULT",label,"changed",changes,"missing from Open With",missing)
        if chosen:
            print("CHOICE RESULT",label,"confirmed",confirmed,"changed",sorted(selected_changes))
            if selected_changes:
                raise AssertionError("A confirmed user choice changed")
        if failures:
            raise RuntimeError(f"Failed actions: {failures}")
        # A candidate must preserve every default at every step and be
        # available on all five types after registration and after opening.
        return not changes and not any(k in missing for k in ("register","open"))


def main():
    if (sys.platform!="darwin" or os.getenv("GITHUB_ACTIONS")!="true"
            or os.getenv("BLOOD_RUNNER")!="github-hosted" or os.getenv("RUNNER_OS")!="macOS"
            or os.getenv("GITHUB_JOB")!="macos-install"):
        raise SystemExit("Requires the disposable GitHub macos-install runner.")
    mode, = sys.argv[1:]
    assert mode in ("observe","chosen")
    APPS.mkdir(exist_ok=True)
    with zipfile.ZipFile(ARCHIVE) as archive:
        packaged = plistlib.loads(archive.read("SimpleMD Blood.app/Contents/Info.plist"))
    assert packaged["CFBundleIdentifier"]==new_id
    print("ZIP ranks", [d["LSHandlerRank"] for d in packaged["CFBundleDocumentTypes"]])
    with tempfile.TemporaryDirectory() as tmp:
        probe = Path(tmp)/"handlers"
        sp.run(["xcrun","swiftc","packaging/handlers.swift","-o",probe],check=True,timeout=120)
        if mode=="chosen":
            # Last in the job. Never carry a deliberate preference into an
            # unchosen comparison, and never infer consent from a timeout.
            trial(probe,packaged,"Blood","Default","packaged","sequence",chosen=True)
            return
        failed = []
        def measure(kind, rank, variant, route):
            try:
                return trial(probe,packaged,kind,rank,variant,route)
            except Exception:
                traceback.print_exc()
                failed.append((kind,rank,variant,route))
                return False

        ranks = ("Default","Owner")
        routes = ("unpacked","register","command","open")
        for rank in ranks:
            for kind in ("Blood","Control"):
                for route in routes:
                    measure(kind,rank,"packaged",route)
            for route in ("register","open"):
                measure("Control",rank,"extensions-only+no-imports+no-extra",route)

        # Only diagnostic copies are modified and ad-hoc signed. The strict
        # install test still uses the untouched downloads, even on failure.
        variants = [
            "packaged", "no-imports", "no-md-import", "no-mdx-import",
            "content-only", "extensions-only", "no-extra", "extra-none", "none",
            "content-only+no-extra", "extensions-only+no-extra",
            "no-imports+content-only", "no-imports+content-only+no-extra",
            "no-imports+extensions-only+no-extra", "no-imports+no-extra",
            "none+no-imports", "none+no-extra", "none+no-imports+no-extra",
            "none+content-only", "none+content-only+no-extra",
            "none+extensions-only+no-extra", "none+extensions-only+no-imports+no-extra",
        ]
        for variant in variants:
            outcomes = {rank:measure("Blood",rank,variant,"sequence") for rank in ranks}
            print("PRESERVES ALL FIVE AND OFFERS BOTH",variant,outcomes)
        if failed:
            raise RuntimeError(f"Unfinished diagnostic trials: {failed}")


if __name__=="__main__":
    main()
