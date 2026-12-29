"""Check exclusions against a real sparse tree without trying to run a project."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from many_reasons import classify, causes, git, tree


class Reasons(unittest.TestCase):
    def test_tree_and_runtime(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            git(root, "init", "-q")
            page = root / "docs/guide.mdx"
            page.parent.mkdir()
            page.write_text("A")
            (root / "public").mkdir()
            (root / "public/map.png").write_bytes(b"placeholder")
            (root / "docs/note.mdx").write_text("Station")
            git(root, "add", ".")
            git(root, "-c", "user.name=Fixture", "-c", "user.email=test@example.org", "commit", "-qm", "fixture")
            git(root, "sparse-checkout", "set", "docs")
            self.assertFalse((root / "public/map.png").exists())

            def check(source, label, flags):
                markup = f"<article><small><span>{label}</span></small></article>".encode()
                misses = dict.fromkeys(flags)
                return dict(repo="fixture", ms=1, misses=misses, details=classify(root, page, source, markup, misses))

            omitted = check("![Train](/map.png)", "Train", ["picture"])
            other = check("![Train](/map.png)", "Train", ["picture", "word"])
            remote = check("![Map](https://example.org/map.png)", "Map", ["picture"])
            local = check("import Note from './note.mdx'", "Missing ./note.mdx", ["unavailable"])
            live = check("<Demo />", "Demo unavailable", ["unavailable"])
            missing = check("![Lost](nowhere.png)", "Lost", ["picture"])
            totals, _ = causes([omitted, other, remote, local, live, missing])
            self.assertEqual(totals["omitted_only"], 1)
            self.assertEqual(totals["picture"], {"omitted": 2, "remote": 1, "unknown": 1})
            self.assertEqual(totals["unavailable"], {"local": 1, "runtime": 1})
            tree.cache_clear()


if __name__ == "__main__":
    unittest.main()
