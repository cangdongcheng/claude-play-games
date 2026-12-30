"""Offline calibration recording checks."""
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import record


class CaptureTest(unittest.TestCase):
    def test_pair_required(self):
        with tempfile.TemporaryDirectory() as folder:
            base = str(Path(folder)/"session")
            for ext in (".json", ".mkv", ".jsonl"):
                self.assertFalse(record.recording_ok(base))
                Path(base+ext).write_bytes(b"sample")
            pulse = Path(base+".pulse")
            self.assertFalse(record.recording_ok(base))
            pulse.write_text(str(time.time()))
            self.assertTrue(record.recording_ok(base))
            with patch("live.recorder"), patch("live.film_path", return_value=base+".mkv"):
                self.assertEqual(record.require_recording(),base)
            pulse.write_text(str(time.time()-2))
            self.assertFalse(record.recording_ok(base))
            pulse.write_text(str(time.time()))
            Path(base+".jsonl").write_bytes(b"")
            self.assertFalse(record.recording_ok(base))
            Path(base+".jsonl").write_bytes(b"sample")
            Path(base+".mkv").unlink()
            self.assertFalse(record.recording_ok(base))

    def test_no_recorder(self):
        with patch("live.recorder"), patch("live.film_path", return_value=None), \
             patch("record.time.monotonic", side_effect=[0,11]):
            with self.assertRaises(RuntimeError):
                record.require_recording()
