"""Exercise the two workflows' push filters without pushing."""
from pathlib import Path
import yaml

workflows = Path(__file__).resolve().parents[3]/'.github/workflows'
marker = 'blood/bench/rivals/RUN'
source = 'blood/app/main.blood'


def events(file):
    return yaml.load((workflows/file).read_text(), Loader=yaml.BaseLoader)['on']


def starts(push, branch, changed):
    def matches(path, pattern):
        if pattern.endswith('/**'):
            return path.startswith(pattern[:-2])
        assert '*' not in pattern
        return pattern == path
    return branch in push['branches'] and any(
        any(matches(path, p) for p in push.get('paths', changed)) and
        not any(matches(path, p) for p in push.get('paths-ignore', []))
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

apart = 'blood/bench/rivals/APART'
workflow = yaml.load((workflows/'blood-apart.yml').read_text(), Loader=yaml.BaseLoader)
assert workflow['on'] == {'push': {'branches': ['blood'], 'paths': [apart]}}
assert workflow['permissions'] == {'contents': 'read'}
assert not starts(main, 'blood', [apart])
assert starts(main, 'blood', [apart, source])
assert not starts(compare['push'], 'blood', [apart])
assert not starts(workflow['on']['push'], 'blood', [marker])
request = workflow['jobs']['request']
assert [step['run'] for step in request['steps'] if step.get('id') == 'files'] == [script.replace(marker, apart)]
mac = workflow['jobs']['apart']
assert mac['if'] == "needs.request.outputs.requested == 'true'"
assert mac['runs-on'] == 'macos-26' and int(mac['timeout-minutes']) <= 75  # A release build with Blood 0.0.30 is part of it.
assert 'strategy' not in mac
assert [step['with']['retention-days'] for step in mac['steps'] if 'upload-artifact' in step.get('uses','')] == ['1','1']
print('The home check uses the same single-file rule on one Mac.')

# Check the native tool requirements without running any disk tool.
steps = yaml.load((workflows/'blood-compare.yml').read_text(), Loader=yaml.BaseLoader)['jobs']['measure']['steps']
check, = [s['run'] for s in steps if s.get('name') == 'Check the unpacker']
with tempfile.TemporaryDirectory() as tmp:
    for name in ('hdiutil', 'ditto', 'codesign'):
        tool = Path(tmp, name)
        tool.write_text('#!/bin/sh\nexit 126\n')
        tool.chmod(0o755)
    for missing in (None, 'ditto', 'hdiutil', 'codesign'):
        if missing:
            Path(tmp, missing).rename(Path(tmp, 'hidden'))
        result = subprocess.run(['/bin/bash', '-e', '-c', check], env={'PATH': tmp},
                                capture_output=True, text=True)
        assert (result.returncode == 0) == (missing is None), result.stderr
        if missing:
            assert missing in result.stderr
            Path(tmp, 'hidden').rename(Path(tmp, missing))
print('The job requires all three Mac tools.')
