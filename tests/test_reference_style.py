"""Guard against regression in the potato-chip visual correction settings."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = json.loads((ROOT / "episodes/potato_chips/scene.json").read_text())
SHOTS = {s["name"]: s for s in SCENE["shots"]}

class ReferenceStyle(unittest.TestCase):
    def test_classic_character_profile(self):
        for look in SCENE["looks"].values():
            self.assertTrue(look["classic_edges"])
            self.assertTrue(look["flat_face"])
        self.assertEqual(SCENE["looks"]["customer"]["hair"], "block_slick")
        self.assertEqual(SCENE["looks"]["chef"]["hair"], "block_short")

    def test_readable_fries(self):
        f = SCENE["props"]["f1"]["args"]
        self.assertGreater(f["ln"] / f["th"], 5)
        self.assertLessEqual(f["n"], 12)
        self.assertEqual(f["th"], SCENE["props"]["w_fries"]["args"]["th"])

    def test_opening_and_crowd_camera(self):
        self.assertGreaterEqual(SCENE["camera_dof_scale"], .8)
        self.assertGreaterEqual(SHOTS["too thick"]["fstop"], 5)
        self.assertGreaterEqual(SHOTS["crowd wants more"]["cam"][0][3], 60)
        self.assertTrue(any(e[1] == "@diners" and e[2] == "pose" and 49 <= e[0] < 51 for e in SCENE["events"]))
        self.assertTrue(any(k == "motes" and q.get("t0", 0) >= 46 for k, q in SCENE["fx"]))

if __name__ == "__main__":
    unittest.main()
