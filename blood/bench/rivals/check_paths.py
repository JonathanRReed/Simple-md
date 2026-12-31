"""Exercise the two workflows' literal push filters without pushing."""
from pathlib import Path
import yaml

workflows = Path(__file__).resolve().parents[3]/'.github/workflows'
marker = 'blood/bench/rivals/RUN'
source = 'blood/app/main.blood'


def events(file):
    return yaml.load((workflows/file).read_text(), Loader=yaml.BaseLoader)['on']


def starts(push, branch, changed):
    assert not any('*' in p for p in push.get('paths', []) + push.get('paths-ignore', []))
    return branch in push['branches'] and any(
        path in push.get('paths', changed) and path not in push.get('paths-ignore', [])
        for path in changed)


compare = events('blood-compare.yml')
assert compare == {'push': {'branches': ['blood'], 'paths': [marker]}}
main = events('blood.yml')['push']
assert not starts(compare['push'], 'main', [marker])
assert not starts(compare['push'], 'blood', [source, '.github/workflows/blood-compare.yml'])
assert starts(compare['push'], 'blood', [marker])
assert starts(main, 'blood', [source, marker])
print('Comparison starts only for its marker on blood.')
if starts(main, 'blood', [marker]):
    print('blood.yml also starts. Its push filter needs paths-ignore for ' + marker)
    assert not starts({**main, 'paths-ignore': [marker]}, 'blood', [marker])
    assert starts({**main, 'paths-ignore': [marker]}, 'blood', [source, marker])
else:
    print('The main workflow skips the marker by itself.')

# Execute the job's extra check against synthetic Git trees. No commits.
import os
import subprocess
import tempfile

job = yaml.load((workflows/'blood-compare.yml').read_text(), Loader=yaml.BaseLoader)['jobs']['request']
script, = [s['run'] for s in job['steps'] if s.get('id') == 'files']
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    out = root/'output'
    env = dict(os.environ, GITHUB_OUTPUT=str(out))

    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root, text=True).strip()

    git('init', '-q')
    env['BEFORE'] = git('write-tree')
    (root/marker).parent.mkdir(parents=True)
    for text, extra, want in [('1', False, True), ('', False, False), ('x'*129, False, False), ('1', True, False)]:
        (root/marker).write_text(text)
        if extra:
            (root/'README.md').touch()
        git('add', '.')
        env['GITHUB_SHA'] = git('write-tree')
        out.write_text('')
        subprocess.run(['bash', '-e', '-c', script], env=env, cwd=tmp, check=True)
        assert (out.read_text().strip() == 'requested=true') == want
print('Only a small run file changed on its own starts the Mac jobs.')

# Exercise the workflow with both layouts of the unpacker's bottle.
steps = yaml.load((workflows/'blood-compare.yml').read_text(), Loader=yaml.BaseLoader)['jobs']['measure']['steps']
setup, = [s['run'] for s in steps if s.get('name') == 'Prepare the unpacker']
check, = [s['run'] for s in steps if s.get('name') == 'Check the unpacker']
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    tools = root/'tools'
    tools.mkdir()
    for name in ('tar', 'dirname', 'gzip'):
        (tools/name).symlink_to('/usr/bin/'+name)
    brew = tools/'brew'
    brew.write_text('#!/bin/sh\nif [ "$1" = --cache ]; then echo bottle.tar.gz; fi\n')
    brew.chmod(0o755)
    env = dict(os.environ, PATH=str(tools), GITHUB_PATH=str(root/'path'))
    for layout in ('wrapped', 'plain', 'broken'):
        for folder in ('bin', 'libexec'):
            path = root/'sevenzip/26'/folder/'7zz'
            path.parent.mkdir(parents=True, exist_ok=True)
            if layout != 'wrapped' and folder == 'libexec':
                path.unlink(missing_ok=True)
                continue
            works = folder == ('libexec' if layout == 'wrapped' else 'bin') and layout != 'broken'
            path.write_text('#!/bin/sh\n' + ('test "$1" = i || exit 1\necho "Dmg HFS APFS"\n' if works else 'exit 126\n'))
            path.chmod(0o755)
        subprocess.run(['tar', '-czf', 'bottle.tar.gz', 'sevenzip'], cwd=root, check=True)
        env['COMPARE_DIR'] = str(root/layout)
        Path(env['COMPARE_DIR']).mkdir()
        Path(env['GITHUB_PATH']).write_text('')
        subprocess.run(['/bin/bash', '-e', '-c', setup], env=env, cwd=root, check=True)
        selected = Path(env['GITHUB_PATH']).read_text().strip()
        result = subprocess.run(['bash', '-e', '-c', check], env=dict(env, PATH=selected+':/usr/bin:/bin'),
                                cwd=root, capture_output=True, text=True)
        assert (result.returncode == 0) == (layout != 'broken'), (layout, result.stderr)
        if layout == 'broken':
            assert '7zz' in result.stderr
print('Both bottle layouts work. A broken unpacker stops the job.')
