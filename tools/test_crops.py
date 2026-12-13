"""Unit tests for tools/crops.py.  Run:  python tools/test_crops.py"""
import json
import os
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crops  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "loop", "reference", "training_yard.jpg")
SPEC = os.path.join(ROOT, "loop", "reference", "training_yard.spec.json")
REQUIRED = ["cabin_roof", "cabin_porch", "chimney", "side_deck", "bag_stand", "wing_chun", "strike_posts",
            "stump_field", "staff_racks", "pergola", "sand_ring", "lawn_fg", "garden_beds", "crop_field",
            "orchard_willows", "hills_sky", "gravel_steps", "front_fence_gate"]


class CropsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="crops_test_")
        with Image.open(REF) as im:
            ref = im.convert("RGB")
        # camera-matched render at a different resolution (1280x720 like the refcam scenario)
        cls.same = os.path.join(cls.tmp, "same.png")
        ref.resize((1280, 720), Image.Resampling.LANCZOS).save(cls.same)
        # damage only the cabin roof region in a copy
        dam = ref.resize((1280, 720), Image.Resampling.LANCZOS)
        x0, y0, x1, y1 = [0.08, 0.28, 0.48, 0.56]
        dam.paste((40, 90, 200), (int(x0 * 1280), int(y0 * 720), int(x1 * 1280), int(y1 * 720)))
        cls.damaged = os.path.join(cls.tmp, "damaged.png")
        dam.save(cls.damaged)

    def test_spec_has_every_brief_crop(self):
        names = [c["name"] for c in crops.load_spec_crops(SPEC)]
        for n in REQUIRED:
            self.assertIn(n, names)
        with open(SPEC, encoding="utf-8") as f:
            self.assertIn("proportions", json.load(f))   # old keys untouched

    def test_identical_render_scores_high(self):
        out = os.path.join(self.tmp, "same")
        self.assertEqual(crops.main([REF, self.same, "--out", out]), 0)
        with open(os.path.join(out, "crops.json"), encoding="utf-8") as f:
            res = json.load(f)
        self.assertEqual(len(res["crops"]), len(REQUIRED))
        self.assertEqual(len(res["worst"]), 3)
        for r in res["crops"]:
            self.assertGreater(r["similarity"], 85, r["name"])
            self.assertTrue(os.path.isfile(r["sheet"]))
        self.assertTrue(os.path.isfile(os.path.join(out, "contact.png")))

    def test_damaged_region_is_worst(self):
        res = crops.run(REF, self.damaged, os.path.join(self.tmp, "dam"), SPEC)
        self.assertEqual(res["worst"][0], "cabin_roof")
        by = {r["name"]: r["similarity"] for r in res["crops"]}
        self.assertLess(by["cabin_roof"], 50)
        self.assertGreater(by["sand_ring"], 85)

    def test_sheet_is_full_resolution_side_by_side(self):
        res = crops.run(REF, self.same, os.path.join(self.tmp, "only"), SPEC, only=["sand_ring", "chimney"])
        self.assertEqual(sorted(r["name"] for r in res["crops"]), ["chimney", "sand_ring"])
        by = {r["name"]: r for r in res["crops"]}
        with Image.open(by["sand_ring"]["sheet"]) as im:
            # ring crop at reference resolution is ~444 px wide: sheet = 2 crops + gap, never shrunk
            self.assertGreaterEqual(im.width, 2 * int(0.33 * 1344) - 4)
        with Image.open(by["chimney"]["sheet"]) as im:
            self.assertGreaterEqual(im.height, crops.MIN_SHEET_H)   # small crop upscaled, not shrunk

    def test_bad_box_rejected(self):
        p = os.path.join(self.tmp, "bad_spec.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"crops": {"x": {"box": [0.5, 0.2, 0.4, 0.3]}}}, f)
        with self.assertRaises(ValueError):
            crops.load_spec_crops(p)


class CriticSchemaTests(unittest.TestCase):
    """tools/critic.py: validate() keeps accepting the old verdict and accepts the new one (6 fixes + detail)."""

    def setUp(self):
        import critic
        self.critic = critic
        self.scores = {"layout": 6, "props": 4, "proportions": 6, "palette": 4, "lighting": 3}

    def test_old_schema_still_valid(self):
        v = self.critic.validate({"scores": self.scores, "overall": 4.5, "top_fixes": ["a", "b", "c"]})
        self.assertEqual(v["top_fixes"], ["a", "b", "c"])
        self.assertNotIn("detail", v)
        v = self.critic.validate({"scores": self.scores, "top_fixes": ["a"]})   # overall missing -> mean
        self.assertAlmostEqual(v["overall"], 4.6)

    def test_new_schema_six_fixes_and_detail(self):
        raw = ('thinking {"scores": {"layout": 0}} ... {"scores": ' + json.dumps(self.scores) + ', "overall": 4,'
               ' "top_fixes": ["1", "2", "3", "4", "5", "6", "7"], "detail": {"cabin_roof": {"score": 3, "note": "bands"},'
               ' "sand_ring": 12, "lawn_fg": "flat"}}')
        v = self.critic.validate(self.critic.extract_json(raw))
        self.assertEqual(len(v["top_fixes"]), 6)
        self.assertEqual(v["detail"]["cabin_roof"], {"score": 3.0, "note": "bands"})
        self.assertEqual(v["detail"]["sand_ring"], {"score": 10.0})
        self.assertEqual(v["detail"]["lawn_fg"], {"note": "flat"})

    def test_bad_scores_rejected(self):
        with self.assertRaises(Exception):
            self.critic.validate({"scores": dict(self.scores, props=11), "top_fixes": ["a"]})
        with self.assertRaises(Exception):
            self.critic.validate({"scores": self.scores, "top_fixes": []})

    def test_prompt_has_brief_and_crops(self):
        tmp = os.path.join(self.critic_tmp(), "c")
        res = crops.run(REF, REF, tmp, SPEC, only=self.critic.CRITIC_CROPS)
        sheets = self.critic.pick_crop_sheets([tmp])
        self.assertEqual([n for n, _, _ in sheets], self.critic.CRITIC_CROPS)
        self.assertEqual(len(res["crops"]), 6)
        p = self.critic.build_prompt(REF, REF, sheets)
        self.assertIn("Most wrong right now", p)          # brief section 8
        self.assertIn("half-buried", p)                    # construction checklist
        self.assertIn("cabin_roof.png", p)
        self.assertIn('"detail"', p)
        lp = self.critic.build_local_prompt(sheets)
        self.assertIn("CROP SHEETS", lp)
        self.assertNotIn('"detail"', self.critic.build_local_prompt())   # no crops -> old schema

    def critic_tmp(self):
        return tempfile.mkdtemp(prefix="critic_test_")


if __name__ == "__main__":
    unittest.main()
