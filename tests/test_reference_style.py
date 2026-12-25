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

class ReferenceFaces(unittest.TestCase):
    """The four reference videos only ever show black oval eyes and brows clear of the hair."""
    def test_black_eyes_and_clear_brows(self):
        import ast
        src = (ROOT / "engine/faces.py").read_text(encoding="utf-8")
        node = next(n for n in ast.parse(src).body if isinstance(n, ast.Assign) and n.targets[0].id == "EYES")
        for call_name, call in zip(node.value.keys, node.value.values):
            p = {k.arg: ast.literal_eval(k.value) for k in call.keywords}
            self.assertNotIn("wide", p, call_name.value)
            h, drop, arch = p["brow"]
            top = h + max(0, -drop * .8) + arch + p.get("th", .021) / 2 + p.get("right", 0)
            self.assertLessEqual(top, .185, call_name.value)

class ClipWindows(unittest.TestCase):
    def test_windows(self):
        from scripts.frames import windows
        self.assertEqual(windows("0-5,28-33", 60), [(0, 5), (28, 33)])
        for bad in ("5-0", "0-5,4-9", "58-61", "7"):
            with self.assertRaises(ValueError):
                windows(bad, 60)

if __name__ == "__main__":
    unittest.main()
