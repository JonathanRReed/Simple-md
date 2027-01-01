"""Verify dual-scorer driver and strict totals-only output on the held half."""
from hashlib import sha1
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import unittest

from many_both import run_split


class ManyBothTest(unittest.TestCase):
    def test_open_and_held_totals_only(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            # Fake exporter script that renders JPEG images and unlabeled <show> branches
            fake_bin = root / "fake-bin"
            fake_bin.write_text(
                "#!/usr/bin/env python3\n"
                "import sys\n"
                "src = open(sys.argv[2]).read()\n"
                "out = sys.argv[3]\n"
                "if 'auth.jpg' in src:\n"
                "    html = '<article>Before <img alt=\"Auth\" src=\"data:image/jpeg;base64,AAAA\"> After</article>'\n"
                "else:\n"
                "    html = '<article><p>Intro</p><p>Next step</p><p>Astro step</p></article>'\n"
                "open(out, 'w').write(html)\n"
            )
            fake_bin.chmod(fake_bin.stat().st_mode | stat.S_IXUSR)

            manifest_lines = []
            for split, repo, fname, body in [
                ("open", "org/open-repo", "docs/pic.mdx", "Before\n\n![Auth](/auth.jpg)\n\nAfter\n"),
                ("held", "org/held-repo", "docs/secret-page.mdx",
                 "Intro\n\n<show when={p === 'next'}>Next step</show>\n<show when={p === 'astro'}>Astro step</show>\n"),
            ]:
                p = root / repo / fname
                p.parent.mkdir(parents=True, exist_ok=True)
                raw = body.encode()
                p.write_bytes(raw)
                blob = sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
                manifest_lines.append(f"{split}\t{repo}\tdeadbeef\t{fname}\t{blob}")
            (root / "pages.tsv").write_text("\n".join(manifest_lines) + "\n")

            open_out = root / "out-open"
            totals_open, _ = run_split(root, "open", fake_bin, open_out)
            self.assertEqual(totals_open["old"]["clear"], 0)
            self.assertEqual(totals_open["new"]["clear"], 1)
            self.assertEqual(totals_open["changes"]["old_fail_new_clear"], 1)
            self.assertTrue((open_out / "results.jsonl").is_file())
            self.assertEqual(len(totals_open["content_sha256"]), 64)
            self.assertEqual(len(totals_open["content2_sha256"]), 64)

            # Held half MUST write ONLY totals.json with zero page names or repos
            held_out = root / "out-held"
            with self.assertRaises(ValueError):
                run_split(root, "held", fake_bin, held_out, articles=True)
            totals_held, receipt_held = run_split(root, "held", fake_bin, held_out)
            self.assertEqual([p.name for p in held_out.iterdir()], ["totals.json"])
            self.assertNotIn("secret-page.mdx", receipt_held)
            self.assertNotIn("held-repo", receipt_held)
            self.assertEqual(totals_held["old"]["clear"], 1)
            self.assertEqual(totals_held["new"]["clear"], 0)
            self.assertEqual(totals_held["new"]["shown_wrongly"], 1)
            self.assertEqual(totals_held["changes"]["old_clear_new_wrong"], 1)
            # Verify --totals-only on open also omits results.jsonl
            open_tot_out = root / "out-open-tot"
            run_split(root, "open", fake_bin, open_tot_out, totals_only=True)
            self.assertEqual([p.name for p in open_tot_out.iterdir()], ["totals.json"])


if __name__ == "__main__":
    unittest.main()
