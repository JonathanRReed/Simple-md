"""Check the publishers' archives before unpacking them on the runner."""
from pathlib import Path
import hashlib
import json
import os
import plistlib
import subprocess

from lib import APPS, HERE, PROGRAM, RUN, bundle, require_runner

SOURCES = {
    'release': ('0.5.0', 'https://github.com/JonathanRReed/Simple-md/releases/download/v0.5.0/SimpleMD-0.5.0-mac-arm64.dmg',
                '879be3601a27fc1e10abe5b250f0587067e4998899ccbd6c4aee741fdca1f8aa'),
    'markedit': ('1.38.0', 'https://github.com/MarkEdit-app/MarkEdit/releases/download/v1.38.0/MarkEdit-1.38.0-apple-silicon.dmg',
                 '9af851af07b3bd4fd99bb54533688adce69b461c776e3b13bce3168a7f447035'),
    'obsidian': ('1.16.2', 'https://github.com/obsidianmd/obsidian-releases/releases/download/v1.16.2/Obsidian-1.16.2.dmg',
                 'fbe15c03e21526a54c8a770de4abbb3fa8b9771bdb8db5a6084c6b0ec50ec81c'),
    'vscode': ('1.151.1', 'https://update.code.visualstudio.com/1.151.1/darwin-arm64/stable',
               'c802ae7f615d363eb5c1b7e69618b8abf5d7423be6cf513966054431a018e643'),
}


def compile_measure(idle=None):
    flags = [f'-DIDLE_FILE="{idle}"'] if idle else []
    subprocess.run(['clang', '-O2', '-fobjc-arc', *flags, '-framework', 'Cocoa', '-framework', 'IOKit',
                    '-framework', 'CoreMedia', '-framework', 'CoreVideo',
                    '-framework', 'Vision', '-framework', 'ScreenCaptureKit', HERE+'/measure.m',
                    '-o', RUN+('/measure-test' if idle else '/measure')], check=True)


class ArchiveError(ValueError):
    """A public reason for rejecting an archive."""


def verify(path, expected=None):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            digest.update(chunk)
    if expected and digest.hexdigest() != expected:
        raise ArchiveError(f'Checksum mismatch for {path.name}')
    return digest.hexdigest()


def copy_image(archive, path):
    require_runner()
    # Never answer an agreement, even if the image metadata missed it.
    info = subprocess.run(['hdiutil', 'imageinfo', '-plist', archive], check=True, timeout=30,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
    if plistlib.loads(info.stdout).get('Properties', {}).get('Software License Agreement'):
        raise ArchiveError('image requires a licence')
    mount = path.parent/'volume'
    subprocess.run(['hdiutil', 'attach', '-readonly', '-nobrowse', '-noautoopen',
                    '-mountpoint', mount, archive], stdin=subprocess.DEVNULL, check=True, timeout=60,
                   stdout=subprocess.DEVNULL)
    try:
        source = mount/path.name
        if not source.is_dir() or source.is_symlink():
            raise ArchiveError('expected app missing from image')
        subprocess.run(['ditto', source, path], check=True, timeout=90)
    finally:
        subprocess.run(['hdiutil', 'detach', mount], check=True, timeout=30)


def prepare(app):
    path = Path(bundle(app))
    dest = Path(RUN, app)
    dest.mkdir()
    if app == 'ours':
        version, source = None, os.environ['GITHUB_SHA']
        archive = Path(RUN, 'SimpleMD Blood.zip')
        subprocess.run(['ditto', '-c', '-k', '--keepParent', path, archive], check=True, timeout=90)
        digest = verify(archive)
    else:
        version, source, expected = SOURCES[app]
        archive = Path(RUN, app + ('.zip' if app == 'vscode' else '.dmg'))
        subprocess.run(['curl', '-fsSL', '--retry', '3', '--proto', '=https', source, '-o', archive],
                       check=True, timeout=240)
        digest = verify(archive, expected)
        if archive.suffix == '.zip':
            subprocess.run(['ditto', '-x', '-k', archive, dest], check=True, timeout=90)
        else:
            copy_image(archive, path)
    subprocess.run(['codesign', '--verify', '--deep', '--strict', path], check=True, timeout=90)
    info = plistlib.loads((path/'Contents/Info.plist').read_bytes())
    if version and info['CFBundleShortVersionString'] != version:
        raise ArchiveError(f'Unexpected {app} version')
    PROGRAM[app] = info['CFBundleExecutable']
    if not os.access(path/'Contents/MacOS'/PROGRAM[app], os.X_OK):
        raise ArchiveError(f'Missing executable for {app}')
    return dict(name=path.stem, version=info['CFBundleShortVersionString'], executable=PROGRAM[app],
                source=source, archive=archive.name, sha256=digest, download_bytes=archive.stat().st_size,
                installed_bytes=sum(p.stat().st_size for p in path.rglob('*') if not p.is_symlink() and p.is_file()))


def prepare_all():
    apps = {}
    for app in APPS:
        try:
            apps[app] = prepare(app)
            continue
        except subprocess.TimeoutExpired as e:
            reason = f'{e.cmd[0]} timed out'
        except subprocess.CalledProcessError as e:
            reason = f'{e.cmd[0]} failed ({e.returncode})'
        except ArchiveError as e:
            reason = str(e)
        except (OSError, KeyError, ValueError, plistlib.InvalidFileException) as e:
            reason = f'app preparation failed ({type(e).__name__})'
        apps[app] = dict(name=Path(bundle(app)).stem, error=reason)
        if app in SOURCES:
            version, source, expected = SOURCES[app]
            apps[app].update(requested_version=version, source=source, expected_sha256=expected)
    return apps


if __name__ == '__main__':
    require_runner()
    compile_measure()
    Path(RUN, 'apps.json').write_text(json.dumps(prepare_all()))
