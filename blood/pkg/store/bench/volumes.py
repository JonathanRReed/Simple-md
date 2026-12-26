"""Use only newly created, privately mounted images. Always detach before cleanup."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

def probe(kind):
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        image = root / 'test.dmg'
        mount = root / 'mount'
        mount.mkdir()
        subprocess.run(['hdiutil', 'create', '-size', '64m', '-fs', kind, '-volname',
                        'StoreProbe', '-quiet', str(image)], check=True)
        subprocess.run(['hdiutil', 'attach', '-nobrowse', '-noautoopen', '-mountpoint',
                        str(mount), str(image)], check=True)
        try:
            assert mount.is_mount()
            path = mount / 'note'
            def save():
                return subprocess.check_output([sys.argv[1], 'race', path, '1'], input=b'.').strip()
            path.write_bytes(b'base')
            result = save()
            print(kind, result, list(mount.glob('simplemd-conflict-*')), flush=True)
            if kind == 'ExFAT':
                assert path.read_bytes() in (b'base', b'local0')
                return
            assert result in (b"saved base", b"conflict base")
            assert path.read_bytes() == (b"local0" if result == b"saved base" else b"base")
            path.write_bytes(b'base')
            with (mount / 'filler').open('wb', buffering=0) as f:
                for size in (1024*1024, 4096, 512):
                    block = os.urandom(size)
                    try:
                        while f.write(block):
                            pass
                    except OSError as e:
                        if e.errno != 28:
                            raise
                result = save()
                print('full', result, flush=True)
                assert result == b'full base' and path.read_bytes() == b'base'
        finally:
            subprocess.run(['hdiutil', 'detach', str(mount)], check=True)
            assert not mount.is_mount()

if __name__ == '__main__':
    for kind in ('HFS+', 'ExFAT'):
        probe(kind)
