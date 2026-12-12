"""Small CPU-only checks for train_build. No model or private audio."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "py"))
import build_dataset as build


class SegmentTest(unittest.TestCase):
    def test_build_preserves_voice_before_final_padding(self):
        sr = 16000
        y = np.tile([.125, -.125], int(5.25 * sr) + 37)
        y[-74:] *= 3  # Distinct marker in the final partial frame.
        with tempfile.TemporaryDirectory() as folder:
            src, out = Path(folder) / "src", Path(folder) / "out"
            src.mkdir()
            sf.write(src / "voice.wav", y, sr)
            with contextlib.redirect_stdout(io.StringIO()) as log:
                rc = build.main(["--voice-only", "--voice-dir", str(src), "--speaker", "demo",
                                 "--out-dir", str(out), "--sample-rate", str(sr), "--max-sec", "10"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(log.getvalue())["built"], 2)
            parts = [sf.read(p)[0] for p in sorted(out.glob("*/*.wav"))]
            pad = int(sr * .16)
            for part in parts:
                self.assertTrue(3 * sr <= len(part) <= 10 * sr)
                self.assertFalse(part[-pad:].any())
            np.testing.assert_array_equal(np.concatenate([p[:-pad] for p in parts]), y)

    def test_no_frame_rounding_or_short_remainders(self):
        for size in (1000, 1001, 1021, 1267, 1999, 2001, 8767):
            y = np.arange(size)
            parts = build.split_by_energy(y, 100, 10, 3)
            self.assertTrue(all(300 <= len(p) <= 1000 for p in parts))
            np.testing.assert_array_equal(np.concatenate(parts), y)

    def test_infeasible_and_invalid_limits(self):
        for lo, hi in [(6, 10), (5, 3), (0, 0)]:
            with self.assertRaises(ValueError):
                build.split_by_energy(np.ones(1001), 100, hi, lo)


if __name__ == "__main__":
    unittest.main()
