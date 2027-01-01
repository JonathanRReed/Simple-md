"""Check the publishers' archives before unpacking them on the runner."""
from pathlib import Path
import hashlib
import json
import os
import plistlib
import subprocess

from lib import APPS, HERE, MACDOWN, PROGRAM, RUN, VIEWS, bundle, require_runner

SOURCES = {
    'macdown': ('3000.0.9', 'https://github.com/schuyler/macdown3000/releases/download/v3000.0.9/MacDown-3000.0.9.dmg',
                '49adf742fa2015ee7c8484d35a6de612a21d919d84d510a031cd441c82cfb555'),
    'zed': ('1.33.0', 'https://github.com/zed-industries/zed/releases/download/v1.33.0/Zed-aarch64.dmg',
                '5d80497d046a802b9b9f418a35a3ff6ff31ccb691bcbba4328a8f0168e626938'),
    'marktext': ('0.24.0', 'https://github.com/marktext/marktext/releases/download/v0.24.0/marktext-mac-arm64-0.24.0.zip',
                '7bba1ada401bbac5be4aa46de8761d0995c986d51643d17ecfecbeaf8251cab3'),
    'zettlr': ('4.11.1', 'https://github.com/Zettlr/Zettlr/releases/download/v4.11.1/Zettlr-4.11.1-arm64.dmg',
                '279f9f690f676e95a655078f549af779a6e1cf26a5deac0dbd944b9886990b48'),
    'release': ('0.5.0', 'https://github.com/JonathanRReed/Simple-md/releases/download/v0.5.0/SimpleMD-0.5.0-mac-arm64.dmg',
                '879be3601a27fc1e10abe5b250f0587067e4998899ccbd6c4aee741fdca1f8aa'),
    'markedit': ('1.38.0', 'https://github.com/MarkEdit-app/MarkEdit/releases/download/v1.38.0/MarkEdit-1.38.0-apple-silicon.dmg',
                 '9af851af07b3bd4fd99bb54533688adce69b461c776e3b13bce3168a7f447035'),
    'obsidian': ('1.16.2', 'https://github.com/obsidianmd/obsidian-releases/releases/download/v1.16.2/Obsidian-1.16.2.dmg',
                 'fbe15c03e21526a54c8a770de4abbb3fa8b9771bdb8db5a6084c6b0ec50ec81c'),
    'vscode': ('1.151.1', 'https://update.code.visualstudio.com/1.151.1/darwin-arm64/stable',
               'c802ae7f615d363eb5c1b7e69618b8abf5d7423be6cf513966054431a018e643'),
}


def compile_measure(idle=None, local=False):
    flags = [f'-DIDLE_FILE="{idle}"'] if idle else []
    if local:
        flags.append('-DLOCAL_MAC')
        subprocess.run(['clang', '-O2', '-fobjc-arc', '-framework', 'Cocoa', '-framework', 'QuartzCore',
                        HERE+'/moving.m', '-o', RUN+'/moving'], check=True)
    subprocess.run(['clang', '-O2', '-fobjc-arc', *flags, '-framework', 'Cocoa', '-framework', 'QuartzCore', '-framework', 'IOKit',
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


def check_bundle(app, path, version):
    subprocess.run(['codesign', '--verify', '--deep', '--strict', path], check=True, timeout=90)
    if app in ('zettlr', 'marktext', 'macdown', 'zed'):
        result = subprocess.run(['spctl', '--assess', '--type', 'execute', '--verbose=2', path],
                                capture_output=True, text=True, timeout=90)
        if result.returncode or 'source=Notarized Developer ID' not in result.stderr:
            raise ArchiveError('Developer ID and notarization not verified')
    info = plistlib.loads((path/'Contents/Info.plist').read_bytes())
    if version and info['CFBundleShortVersionString'] != version:
        raise ArchiveError(f'Unexpected {app} version')
    PROGRAM[app] = info['CFBundleExecutable']
    exe = path/'Contents/MacOS'/PROGRAM[app]
    if not os.access(exe, os.X_OK):
        raise ArchiveError(f'Missing executable for {app}')
    subprocess.run(['lipo', exe, '-verify_arch', 'arm64'], check=True, timeout=30)
    return dict(name=path.stem, version=info['CFBundleShortVersionString'], executable=PROGRAM[app],
                identifier=info['CFBundleIdentifier'],
                installed_bytes=sum(p.stat().st_size for p in path.rglob('*') if not p.is_symlink() and p.is_file()))


def prepare(app):
    # https://github.com/marktext/marktext/releases/tag/v0.24.0 explicitly identifies unsigned builds.
    if app == 'marktext':
        raise ArchiveError('unsigned Mac build (publisher release notes)')
    # https://zed.dev/terms 13.1 and 13.2, November 18, 2026: performance information is confidential.
    if app == 'zed':
        raise ArchiveError('terms treat performance figures as confidential')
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
    checked = check_bundle(app, path, version)
    if app == 'macdown':
        require_runner()  # This writes the settings of the Mac itself.
        subprocess.run(['defaults', 'import', checked['identifier'], '-'], input=plistlib.dumps(MACDOWN),
                       check=True, timeout=30)
    return dict(checked, source=source, archive=archive.name,
                sha256=digest, download_bytes=archive.stat().st_size)


def prepare_all(loader=None):
    apps = {}
    for app in APPS:
        if app in VIEWS:
            base = apps[VIEWS[app]]
            apps[app] = dict(base, name=base['name']+' (source)')
            continue
        try:
            apps[app] = (loader or prepare)(app)
            continue
        except subprocess.TimeoutExpired as e:
            reason = f'{e.cmd[0]} timed out'
        except subprocess.CalledProcessError as e:
            reason = 'signature verification failed' if e.cmd[0] == 'codesign' else f'{e.cmd[0]} failed ({e.returncode})'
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
