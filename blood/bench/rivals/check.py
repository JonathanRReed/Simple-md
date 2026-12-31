"""Headless checks. Never open an app or download anything."""
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

import lib
import prepare


class Inputs(unittest.TestCase):
    def test_host(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(SystemExit):
                lib.require_runner()

    def test_reject_archive(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d, "standin.zip")
            archive.write_bytes(b"standin")
            for _, _, expected in prepare.SOURCES.values():
                with self.assertRaises(ValueError):
                    prepare.verify(archive, expected)

    def test_same_notes(self):
        texts = lib.notes()
        self.assertEqual(len(texts['five'].encode()), 5_000_000)
        self.assertIn('<Card', texts['mdx'])
        with tempfile.TemporaryDirectory() as d, patch.object(lib, "RUN", d):
            for app in lib.APPS:
                for kind, body in texts.items():
                    self.assertTrue(body.startswith('# ' + lib.WORD + ' '))
                    with lib.profile(app, kind, body):
                        path = Path(lib.note(app, kind))
                        self.assertEqual(path.read_bytes(), body.encode())
                        self.assertEqual(lib.env(app)['HOME'], lib.home(app))
                        self.assertTrue(lib.command(app, kind)[0].startswith(lib.bundle(app)))
                    self.assertFalse(path.exists())


if __name__ == '__main__':
    unittest.main()
