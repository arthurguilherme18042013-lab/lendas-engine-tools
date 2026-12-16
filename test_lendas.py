import tempfile
import unittest
from pathlib import Path
from lendas import read_frames, report


class FrameTests(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "capture.csv"
            path.write_text(text, encoding="utf-8-sig")
            return read_frames(path)

    def test_csv(self):
        self.assertEqual(self.read("ID,FrameTime\n1,12\nID,FrameTime\n[Metadata],x"), [12])

    def test_decimal_comma(self):
        self.assertEqual(self.read("FrameTime;ID\n12,3;1"), [12.3])

    def test_unreal_extended_header(self):
        text = "Events,FrameTime\n,10\n,20,2\nEvents,FrameTime,Count\n[HasHeaderRowAtEnd],1"
        self.assertEqual(self.read(text), [10, 20])

    def test_invalid(self):
        for bad in ["nan", "inf", "0", "-1", "oops"]:
            with self.assertRaisesRegex(ValueError, "line 2"):
                self.read("FrameTime\n" + bad)

    def test_mean_and_streak(self):
        r = report([10, 20, 30, 20], target=50)
        self.assertEqual(r["mean_fps"], 50)
        self.assertEqual(r["longest_over_budget_run"], 1)
        self.assertEqual(r["over_budget_pct"], 25)

    def test_tail(self):
        r = report([10] * 198 + [25, 75])
        self.assertEqual(r["low_1pct_fps"], 20)
        self.assertEqual(r["p99_ms"], 10)

    def test_skip(self):
        self.assertEqual(report([200, 10, 20], skip=1)["worst_frame"], 3)

    def test_no_data(self):
        for frames in [[], [10]]:
            with self.assertRaises(ValueError):
                report(frames, skip=1)
