"""Check PDF content against Select All and Copy. Use the real.py corpus on copies."""
import glob
import os
from pathlib import Path
import random
import resource
import subprocess
import sys
import tempfile
import time
import unicodedata
import xml.etree.ElementTree as ET

assert os.environ.get("MAC_SLOT_HELD")
binary, project = sys.argv[1:3]
files = [f for r in ('old-app/node_modules', 'blood-src')
         for f in glob.glob(project+'/'+r+'/**/*.md', recursive=True)
         if 100 < os.path.getsize(f) < 400000]
random.Random(99).shuffle(files)


def compact(text):
    return ''.join(unicodedata.normalize("NFKC",text).split())


def export(src, pdf):
    return subprocess.check_output([binary, '--headless-render', src, pdf, '--pdf'], timeout=90).decode()


def readback(pdf):
    text = subprocess.check_output(['pdftotext','-raw',pdf,'-']).decode()
    body = []
    for n, page in enumerate(text.rstrip('\f').split('\f'), 1):
        number, _, rest = page.partition('\n')
        assert number.strip() == str(n), (pdf,n,number)
        body.append(rest)
    return ''.join(body)


def bounds(pdf):
    raw = subprocess.check_output(['pdftotext','-bbox',pdf,'-'])
    # Poppler can emit the two UTF-16 halves of a non-BMP PDF title
    # as separate UTF-8 sequences. Recombine pairs, reject lone halves.
    xml = raw.decode('utf-8', 'surrogatepass').encode('utf-16', 'surrogatepass').decode('utf-16')
    pages = ET.fromstring(xml).findall('.//{*}page')
    assert pages
    for page in pages:
        for word in page.findall('.//{*}word'):
            for axis, size in [('x','width'),('y','height')]:
                assert 0 <= float(word.get(axis+'Min')) <= float(word.get(axis+'Max')) <= float(page.get(size)), (word.text,word.attrib)


print("load",os.getloadavg(),flush=True)
with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as folder:
    folder = Path(folder).resolve()
    src = folder/'page.md'
    if 'large' in sys.argv:
        src.write_bytes((b'# Notes\n\n'+(b'A line of plain text for printing. '*26+b'\n\n')*6000)[:5000000])
        start = time.monotonic()
        pdf = src.with_suffix('.pdf')
        expected = export(src,pdf)
        print("elapsed", time.monotonic()-start,"rss",resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,"pdf",pdf.stat().st_size,flush=True)
        assert compact(readback(pdf)) == compact(expected)
        sys.exit()
    passed = tagged = 0
    assert len(files) >= 120
    for i, path in enumerate(files[:120]):
        data = Path(path).read_bytes()
        if i%6%3 == 1:
            data = data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
        if i%6%3 == 2 and not data.startswith(b'\xef\xbb\xbf'):
            data = b'\xef\xbb\xbf'+data
        src.write_bytes(data)
        pdf = Path(folder)/f'{i}.pdf'
        want = compact(export(src,pdf))
        got = compact(readback(pdf))
        bounds(pdf)
        semantic = subprocess.check_output(['build/read_pdf',pdf]).decode()
        if compact(semantic) == want:
            tagged += 1
        else:
            print("tag mismatch",i,flush=True)
        if want == got:
            passed += 1
        else:
            at = next((j for j in range(min(len(got),len(want))) if want[j]!=got[j]), min(len(got),len(want)))
            print(i,Path(path).name,at,repr(want[at:at+24]),repr(got[at:at+24]),flush=True)
    print("matched",passed,"of 120, tagged",tagged)
    assert tagged == 120
    assert passed == 120
