"""Use only newly created, privately mounted images. Always detach before cleanup."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from attack import race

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
            assert result == b'saved base' and path.read_bytes() == b'local0'
            assert [x.name for x in mount.glob('simplemd-*')] == []
            path.write_bytes(b'')
            result = save()
            print(kind, 'from empty', result, [x.name for x in mount.iterdir()], flush=True)
            assert result == b'saved' and path.read_bytes() == b'local0'
            new = mount / 'new'
            new.mkdir()
            # Plain rename can't rule out a whole new file arriving in the instant the name is free.
            totals = race(new, 300 if kind == 'HFS+' else 150, () if kind == 'HFS+' else ('outside lost 1',))
            assert totals['outside lost 1'] < 10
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
                assert (result, path.read_bytes()) in ((b'full base', b'base'), (b'saved base', b'local0'))
        finally:
            subprocess.run(['hdiutil', 'detach', str(mount)], check=True)
            assert not mount.is_mount()

if __name__ == '__main__':
    # Never FAT: on 2026-12-26 macOS 27.4's FAT driver hung for good in renamex_np during the race, and the
    # forced eject after it blocked diskarbitrationd, so that no disk could be mounted until a restart.
    # Never kill this script or eject by force either. Ask before running it at all.
    assert sys.argv[2:] and set(sys.argv[2:]) <= {'HFS+', 'ExFAT'}, 'name HFS+ or ExFAT'
    for kind in sys.argv[2:]:
        probe(kind)
