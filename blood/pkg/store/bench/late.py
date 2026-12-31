"""Another program goes on writing into a version after a save replaced it. See the table in session/SAVES.md.
Each case has its own folder and its own app, so they run side by side."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os, sys, subprocess, tempfile, time, traceback

exe = Path(sys.argv[1]).resolve()
BEFORE = b'one\ntwo\nthree\n'

class Case:
    def __init__(self, body=b'^mine', rounds=1, after='', seconds=20, mode='ab', text=BEFORE):
        self.box = tempfile.TemporaryDirectory()
        self.root = Path(self.box.name).resolve()
        self.doc = self.root/'note.md'
        self.doc.write_bytes(text)
        self.f = self.doc.open(mode, buffering=0)
        self.rounds = rounds
        self.p = subprocess.Popen([exe, 'late', self.doc, body, str(rounds), after, str(seconds)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        assert self.p.stdout.read(1) == b'.'
    def save(self):
        self.go()
        said = [self.p.stdout.readline().split() for _ in range(self.rounds)]
        assert all(s[0] == b'ok' for s in said), said
        self.took = [int(s[-1]) for s in said]
    def go(self):
        self.p.stdin.write(b'.')
        self.p.stdin.flush()
    def line(self): return self.p.stdout.readline().strip()
    def end(self):
        self.f.close()
        rest = self.p.stdout.read().split(b'\n')[:-1]
        assert self.p.wait() == 0
        return rest
    def name(self, said):
        assert said.startswith(b'beside '), said
        return Path(said[7:].decode()).name
    def beside(self, said, kept, text): assert self.files() == kept | {self.name(said): text}, self.files()
    def files(self): return {x.name: x.read_bytes() for x in self.root.iterdir()}
    def only(self, *words):
        files = self.files()
        assert list(files) == ['note.md'], files
        for w in words: assert files['note.md'].count(w) == 1, (w, files)
        return files['note.md']

def pause(seconds):
    c = Case()
    c.save()
    time.sleep(seconds)
    c.f.write(b'theirs\n')
    c.f.close()
    assert c.line() == b'told'
    c.only(b'mine\none\ntwo\nthree\ntheirs\n')
    assert c.end() == [b'gone']

def halfway(seconds):
    # It empties the note and writes it anew, with a rest in the middle.
    c = Case(mode='r+b')
    c.save()
    c.f.truncate(0)
    c.f.write(b'one\ntw')
    time.sleep(seconds)
    c.only(b'one\ntwo\nthree\n', b'mine\n')
    c.f.write(b'o changed\nthree\n')
    c.f.close()
    assert c.line() == b'told'
    assert c.only() == b'mine\none\ntwo changed\nthree\n', c.files()
    assert c.end() == [b'gone']

def one_place():
    c = Case(body=b'one\ntwo of mine\nthree\n', mode='r+b')
    c.save()
    time.sleep(.4)
    c.f.write(b'one\ntwo of theirs\nthree\n')
    c.f.close()
    c.beside(c.line(), {'note.md': b'one\ntwo of mine\nthree\n'}, b'one\ntwo of theirs\nthree\n')
    assert c.end() == [b'gone']

def one_end():
    # Both wrote at the end. Nobody but the user can say in which order.
    c = Case(body=b'+mine')
    c.save()
    time.sleep(.4)
    c.f.write(b'theirs\n')
    c.f.close()
    c.beside(c.line(), {'note.md': BEFORE+b'mine\n'}, BEFORE+b'theirs\n')
    assert c.end() == [b'gone']

def silent():
    # A program that only keeps the note open, all day.
    c = Case(seconds=4)
    c.save()
    time.sleep(2)
    c.only(b'mine\n')
    assert c.line() == b'kept'
    c.only(b'mine\n')
    c.end()

def lets_go(seconds):
    c = Case()
    c.save()
    time.sleep(seconds)
    c.f.close()
    assert c.line() == b'gone'
    c.only(b'mine\n')
    c.end()

def closes_at_once():
    c = Case()
    c.f.close()
    c.save()
    assert c.took[0] < 200, c.took
    assert c.line() == b'gone'
    c.only(b'mine\n')
    c.end()

def never_rests():
    c = Case(seconds=30)
    c.save()
    want = [b'part %d.\n' % i for i in range(5)]
    for part in want:
        time.sleep(1.6)
        c.f.write(part)
    c.f.close()
    told = [c.line() for _ in range(3)]
    assert told == [b'told']*3, told
    rest = c.end()
    assert rest[-1] == b'gone' and set(rest[:-1]) <= {b'told'}, rest
    c.only(BEFORE, b'mine\n', b''.join(want))

def chatter():
    # It never rests for a second. Its words don't wait for the end.
    c = Case(seconds=30)
    c.save()
    want = []
    for i in range(50):
        want.append(b'%d.\n' % i)
        c.f.write(want[-1])
        time.sleep(.25)
    assert want[20] in c.doc.read_bytes()
    c.f.close()
    rest = c.end()
    assert rest[-1] == b'gone' and 2 <= len(rest) <= 4 and set(rest[:-1]) == {b'told'}, rest
    c.only(BEFORE, b'mine\n', b''.join(want))

def shorter():
    # It made the note shorter and keeps it open.
    c = Case(seconds=60, mode='r+b')
    c.save()
    c.f.truncate(0)
    c.f.write(b'one\nthree\n')
    time.sleep(25)
    c.only(BEFORE, b'mine\n')
    first = c.line()
    c.beside(first, {'note.md': b'mine\n'+BEFORE}, b'one\nthree\n')
    # It was only halfway. The rest goes where it belongs.
    c.f.write(b'four\n')
    c.f.close()
    assert c.line() == b'told'
    c.beside(first, {'note.md': b'mine\none\nthree\nfour\n'}, b'one\nthree\n')
    assert c.end() == [b'gone']

def goes_on():
    # Its words don't fit, and it keeps writing. One file now, and one when it is done.
    c = Case(body=b'one\ntwo of mine\nthree\n', mode='r+b', seconds=60)
    c.save()
    note = {'note.md': b'one\ntwo of mine\nthree\n'}
    text = b'one\ntwo of theirs\nthree\n'
    c.f.write(text)
    first = c.line()
    c.beside(first, note, text)
    words = b''
    for i in range(12):
        c.f.write(b'%d.\n' % i)
        words += b'%d.\n' % i
        time.sleep(1.1)
    c.beside(first, note, text)
    c.f.close()
    c.beside(c.line(), note | {c.name(first): text}, text+words)
    assert c.end() == [b'gone']

def ten_saves():
    c = Case(body=b'^again', rounds=10)
    c.save()
    # Only the first save meets the program.
    assert sorted(c.took)[8] < 200, c.took
    c.f.write(b'theirs\n')
    c.f.close()
    assert c.line() == b'told'
    assert c.end() == [b'gone']
    files = c.files()
    assert list(files) == ['note.md'] and files['note.md'].count(b'again\n') == 10 and files['note.md'].count(b'theirs\n') == 1, files

def killed():
    c = Case()
    c.save()
    c.f.write(b'the')
    c.p.kill()
    assert c.p.wait() == -9
    c.f.write(b'irs\n')
    c.f.close()
    assert c.only() == b'mine\n'+BEFORE

def quits(half):
    c = Case(after='quit', mode='r+b' if half else 'ab')
    c.save()
    if half: c.f.truncate(0)
    c.f.write(b'theirs\n')
    c.go()
    said = c.line()
    if half:
        assert said.startswith(b'beside '), said
        name = Path(said[7:].decode()).name
        assert c.files() == {'note.md': b'mine\n'+BEFORE, name: b'theirs\n'}, c.files()
    else:
        assert said == b'told', said
        c.only(BEFORE, b'mine\n', b'theirs\n')
    assert c.end() == [b'gone']

def beside(what):
    c = Case(after='quit' if what in ('unreadable', 'dir', 'huge') else '')
    c.save()
    mine = c.doc.read_bytes()
    kept = {}
    if what == 'gone': c.doc.unlink()
    elif what == 'symlink':
        c.doc.unlink()
        other = c.root/'unrelated.md'
        other.write_bytes(b'unrelated\n')
        c.doc.symlink_to(other)
        kept = {'unrelated.md': b'unrelated\n', 'note.md': b'unrelated\n'}
    elif what == 'replaced':
        # The same words, put there by a third program. It could be any file.
        new = c.root/'new'
        new.write_bytes(mine)
        new.replace(c.doc)
        kept = {'note.md': mine}
    elif what == 'unreadable':
        os.chmod(c.doc, 0)
        kept = {'note.md': mine}
    elif what == 'dir':
        c.doc.unlink()
        c.doc.mkdir()
    elif what == 'huge':
        with c.doc.open('r+b') as nf: os.ftruncate(nf.fileno(), 68*1024*1024)
    else:
        c.doc.rename(c.root/'moved.md')
        kept = {'moved.md': mine}
        if what == 'another': c.doc.write_bytes(b'another document\n'); kept['note.md'] = b'another document\n'
    c.f.write(b'theirs\n')
    c.f.close()
    if what in ('unreadable', 'dir', 'huge'): c.go()
    said = c.line()
    if what == 'unreadable': os.chmod(c.doc, 0o600)
    assert said.startswith(b'beside '), said
    name = Path(said[7:].decode()).name
    if what in ('dir', 'huge'):
        assert (c.root/name).read_bytes() == BEFORE+b'theirs\n'
    else:
        assert c.files() == kept | {name: BEFORE+b'theirs\n'}, c.files()
    assert c.end() == [b'gone']

def bytes_stay():
    text = '\ufeffeins\r\nzwei\r\n\r\nä'.encode()
    c = Case(text=text, body='^ö'.encode())
    c.save()
    c.f.write('ü\r\nthéirs'.encode())
    c.f.close()
    assert c.line() == b'told'
    assert c.only() in ('\ufefföXeins\r\nzwei\r\n\r\näü\r\nthéirs'.replace('X', e).encode() for e in ('\n', '\r\n')), c.files()
    c.end()

def moved_by_app():
    c = Case(after='move')
    c.save()
    time.sleep(.4)
    c.f.write(b'theirs\n')
    c.f.close()
    assert c.line() == b'told'
    files = c.files()
    assert list(files) == ['note.md.moved'] and files['note.md.moved'].count(b'theirs\n') == 1 and b'mine\n' in files['note.md.moved'], files
    c.end()

CASES = [(pause, .3), (pause, 1), (pause, 5), (halfway, .3), (halfway, 1), (halfway, 5), (one_place,), (one_end,), (silent,), (lets_go, .5), (lets_go, 3),
    (closes_at_once,), (never_rests,), (chatter,), (shorter,), (goes_on,), (ten_saves,), (killed,), (quits, False), (quits, True), (beside, 'gone'), (beside, 'moved'), (beside, 'another'), (beside, 'symlink'), (beside, 'replaced'), (beside, 'unreadable'), (beside, 'dir'), (beside, 'huge'), (bytes_stay,), (moved_by_app,)]

def attempt(case):
    try: case[0](*case[1:]); return True
    except Exception as e:
        print('FAILED', case[0].__name__, *case[1:], type(e).__name__, traceback.format_exc()[-700:], flush=True)
        return False

def late(rounds=1):
    # Few at once, or the saves wait for each other's disk.
    with ThreadPoolExecutor(8) as pool: good = list(pool.map(attempt, CASES*rounds))
    print(sum(good), 'of', len(good), 'cases of late words passed', flush=True)
    assert all(good)

if __name__ == '__main__': late(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
