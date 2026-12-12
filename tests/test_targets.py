import tempfile
import unittest
import threading
from pathlib import Path
from nuke_files import targets, scan

class Tests(unittest.TestCase):
    def test_scan_and_dedup(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            f = p / "test [literal].txt"
            f.write_bytes(b"abc")
            self.assertEqual(targets([str(p), str(f), str(p)]), [p])
            self.assertEqual(scan([p], threading.Event()), (3, 1, False))

    def test_root_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                targets([Path(d).anchor])

    def test_missing_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                targets([str(Path(d) / "missing")])
