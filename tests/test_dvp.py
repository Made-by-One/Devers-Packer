import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from dvp import build


class DvpTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = Path(tmp.name) / "game"
        self.dest = self.game.with_suffix(".dvp")
        (self.game / "bin").mkdir(parents=True)
        (self.game / "bin" / "Demo.exe").write_bytes(b"fixture")

    def pack(self, **kw):
        return build(self.game, self.dest, "Demo", "Demo.exe", **kw)

    def test_roundtrip(self):
        m = self.pack(game_id="mbo-demo", game_version="1.0.0", workmods=True)
        with zipfile.ZipFile(self.dest) as z:
            self.assertEqual(m, json.loads(z.read("manifest.json")))
            self.assertEqual(z.read(m["exe"]), b"fixture")
        self.assertEqual(m["version"], "1.0")

    def test_conflict_preserves_previous(self):
        self.pack()
        before = self.dest.read_bytes()
        (self.game / "Manifest.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "reserved"):
            self.pack()
        self.assertEqual(self.dest.read_bytes(), before)

    def test_invalid_identity(self):
        for value in ("", "default", "../folder", "foo bar", "CON", "con"):
            with self.assertRaises(ValueError):
                self.pack(game_id=value, workmods=True)

    def test_nested_manifest_allowed(self):
        (self.game / "bin" / "manifest.json").write_text("{}")
        self.assertNotIn("game_id", self.pack())

    def test_interrupted_write(self):
        self.dest.write_bytes(b"old")
        with self.assertRaises(ZeroDivisionError):
            self.pack(progress=lambda *_: 1/0)
        self.assertEqual(self.dest.read_bytes(), b"old")
