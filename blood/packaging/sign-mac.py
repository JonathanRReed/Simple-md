"""Inventory the finished bundle and sign its code inside out."""
from pathlib import Path
import os
import plistlib
import subprocess
import sys

extensions = Path(__file__).resolve().parents[1]/"app/native/preview"
policies = {
    "com.jonathanrreed.simplemd-blood.preview": extensions/"preview.entitlements",
    "com.jonathanrreed.simplemd-blood.thumbnail": extensions/"thumbnail.entitlements",
}


def inventory(app):
    # A bundle signature covers its main executable. Sign other Mach-O files
    # separately, including helpers and libraries without filename extensions.
    code = {}
    executables = set()
    for path in [app, *app.rglob("*")]:
        if path.is_symlink():
            if not path.resolve(strict=True).is_relative_to(app):
                raise ValueError(f"External link in app: {path}")
            continue
        if path.is_file():
            if b"Mach-O" in subprocess.check_output(["file","-b",path]):
                executables.add(path)
            continue
        if path.suffix not in {".app",".appex",".xpc",".framework",".bundle"}:
            continue
        framework = path.suffix==".framework"
        manifest = path/("Resources/Info.plist" if framework else "Contents/Info.plist")
        info = plistlib.loads(manifest.read_bytes())
        binary = path/("" if framework else "Contents/MacOS")/info["CFBundleExecutable"]
        policy = policies[info["CFBundleIdentifier"]] if path.suffix==".appex" else None
        code[path] = (binary.resolve(strict=True),policy)
    for bundle,(binary,_) in code.items():
        if binary not in executables:
            raise ValueError(f"Missing or invalid executable in {bundle}")
        executables.remove(binary)
    for path in executables:
        code[path] = (path,None)
    return sorted(code.items(),key=lambda pair:(-len(pair[0].parts),pair[0]))


def sign(app,chain=None):
    targets = inventory(app.resolve())
    identity = os.environ["BLOOD_SIGN_IDENTITY"] if chain else "-"
    options = ["--timestamp","--options","runtime","--keychain",chain] if chain else []
    for target,(binary,policy) in targets:
        print("Code",binary.relative_to(app.resolve()),"in",target.name,
              "entitlements",policy.name if policy else "none",flush=True)
        flags = ["--entitlements",policy,"--generate-entitlement-der"] if policy else []
        subprocess.run(["codesign","--force",*options,*flags,"--sign",identity,target],check=True)
        if policy:
            actual = subprocess.check_output(["codesign","-d","--entitlements","-","--xml",target])
            if plistlib.loads(actual)!=plistlib.loads(policy.read_bytes()):
                raise ValueError(f"Wrong entitlements on {target}")
    subprocess.run(["codesign","--verify","--deep","--strict","--verbose=2",app],check=True)


if __name__=="__main__":
    sign(Path(sys.argv[1]),*sys.argv[2:])
