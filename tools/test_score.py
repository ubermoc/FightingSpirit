"""Unit tests for tools/score.py.  Run:  python tools/test_score.py"""
import json
import os
import sys
import tempfile
import unittest

from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import score  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "loop", "reference", "training_yard.jpg")


class ScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="score_test_")
        with Image.open(REF) as im:
            ref = im.convert("RGB")
        cls.grey = os.path.join(cls.tmp, "grey.png")
        Image.new("RGB", ref.size, (128, 128, 128)).save(cls.grey)
        # slightly shifted (12 px right, 6 px down at full size) and blurred copy
        shifted = Image.new("RGB", ref.size)
        shifted.paste(ref, (12, 6))
        shifted.paste(ref.crop((0, 0, 12, ref.size[1])), (0, 6))
        shifted = shifted.filter(ImageFilter.GaussianBlur(1.5))
        cls.shift = os.path.join(cls.tmp, "shift.png")
        shifted.save(cls.shift)
        cls.black = os.path.join(cls.tmp, "black.png")
        Image.new("RGB", (320, 180), (2, 2, 2)).save(cls.black)

    def run_score(self, render, name):
        out = os.path.join(self.tmp, name)
        rc = score.main([REF, render, "--out", out])
        self.assertEqual(rc, 0)
        with open(os.path.join(out, "score.json"), encoding="utf-8") as f:
            res = json.load(f)
        self.assertTrue(os.path.isfile(os.path.join(out, "compare.png")))
        with Image.open(os.path.join(out, "compare.png")) as im:
            self.assertEqual(im.size[0], 3 * score.W)
        for k in ("score", "ssim", "color", "hist", "edges", "worst_regions"):
            self.assertIn(k, res)
        self.assertEqual(len(res["worst_regions"]), 4)
        for wcell in res["worst_regions"]:
            for k in ("cell", "row", "col", "delta"):
                self.assertIn(k, wcell)
        return res

    def test_identical_is_about_100(self):
        res = self.run_score(REF, "same")
        print("identical:", res["score"])
        self.assertGreaterEqual(res["score"], 99.0)

    def test_flat_grey_is_low(self):
        res = self.run_score(self.grey, "grey")
        print("grey:", res["score"], [w["cell"] for w in res["worst_regions"]])
        self.assertLess(res["score"], 40.0)

    def test_shifted_blurred_is_high(self):
        res = self.run_score(self.shift, "shift")
        print("shift+blur:", res["score"])
        self.assertGreater(res["score"], 80.0)

    def test_ordering(self):
        a = self.run_score(self.shift, "o1")["score"]
        b = self.run_score(self.grey, "o2")["score"]
        self.assertGreater(a, b + 30)

    def test_location_names(self):
        res = self.run_score(self.grey, "names")
        for wcell in res["worst_regions"]:
            self.assertEqual(wcell["cell"], f"{score.ROW_NAMES[wcell['row']]}-{score.COL_NAMES[wcell['col']]}")
        self.assertIn("lower-right", [f"{score.ROW_NAMES[2]}-{score.COL_NAMES[3]}"])

    def test_black_detection(self):
        self.assertEqual(score.image_stats(self.black)[2], 1)
        self.assertEqual(score.image_stats(REF)[2], 0)
        self.assertEqual(score.main(["--stats", self.black]), 1)
        self.assertEqual(score.main(["--stats", REF]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
