"""Tests of the placement proxy. Synthetic records never enter the research metrics."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"research"/"v2"))
from mix_positions import words, brute
from mix_metrics import ALGORITHMS, project, sample, compare, totals


def seq(t):
    return [(n, x) for n, part in enumerate(t.split("|")) for x in part.split()]


def panel():
    t = dict(codes=[1, 0, 1], intro=dict(above=True))
    return dict(tokens=10, blocks=[dict(id=i, first=j, n=n)
                 for i, (j, n) in enumerate([(0, 4), (4, 2), (7, 3)])],
                score={k: [t.copy()] for k in ALGORITHMS})


class PlacementTests(unittest.TestCase):
    def test_surrogate_pair_offsets(self):
        data = dict(text="🧪 A δ", tokens=2)
        self.assertEqual(words(data, [(3, 4, 0), (5, 6, 1)]), [(0, "A"), (1, "δ")])
        with self.assertRaises(AssertionError):
            words(data, [(3, 4, 0), (3, 4, 1)])

    def test_overlap(self):
        t = [seq(x) for x in ("A a B", "B c d", "A a B c d e")]
        self.assertEqual(brute(t, 3), dict(masks="113220", witnesses=6, valid=[True]*3, isolated=0))

    def test_boundaries(self):
        a = seq("One Two Three")
        b = seq("one Two Three")
        c = seq("One Two|Three")
        self.assertEqual(brute([a,b,c], 3)["isolated"], 3)
        self.assertEqual(brute([a,b,a], 3)["masks"], "111")
        self.assertEqual(brute([a,b,b], 3)["masks"], "222")

    def test_unchecked(self):
        d = panel()
        d["score"]["luca"][0]["codes"] = [1, None, 1]
        r = project(d, "1123022022", 0)
        self.assertEqual(r["common"], [1,2,3,1])
        self.assertEqual(r["complete"], [2,2,5,1])
        self.assertEqual(r["crossing"]["quick"], [0,0,1,1])
        self.assertEqual(sample(r, "quick", 0), (2,3,2,3,5,3.0))

    def test_empty_reference(self):
        d = panel()
        d["score"]["desklib"] = None
        r = project(d, "1123022022", 0)
        self.assertEqual(r["common"], [0,0,0,0])
        v = compare([r], 32, 80)["luca"]["flag"]["statistics"]
        self.assertIsNone(v["recallB"]["value"])
        self.assertEqual(v["recallB"]["validDraws"], 0)
        self.assertEqual(v["allRecallB"]["value"], 0)

    def test_fixed_review_volume(self):
        r = project(panel(), "1123022022", 0)
        self.assertEqual(sample(r, "quick", 0), (2,4,2,3,5,20/6))
        r["cuts"]["quick"][1] = False
        self.assertEqual(sample(r, "quick", 1), (2,4,0,0,5,0))
        stats = compare([r], 3, 100)["quick"]
        self.assertAlmostEqual(stats["flag"]["statistics"]["recallGain"]["value"], (3-20/6)/4)
        self.assertEqual(stats["coverageThenFlag"]["statistics"]["recallB"]["value"], 0)

    def test_sampling_is_within_paper(self):
        a = project(panel(), "1111111111", 0)
        b = project(panel(), "2222222222", 0)
        a["flags"]["quick"] = [0,0,0,0]
        v = compare([a,b], 4, 200)["quick"]["flag"]["statistics"]
        # A pooled shuffle would attribute gain to finding paper B, even
        # though within that paper every single position is B.
        self.assertEqual(v["recallGain"]["value"], 0)
        self.assertEqual(v["recallGain"]["hi"], 0)
        self.assertLess(v["recallGain"]["validDraws"], 200)

    def test_invalid_intersections(self):
        d = panel()
        d["blocks"][2]["first"] = 5
        with self.assertRaises(AssertionError):
            project(d, "0000000000", 0)
        with self.assertRaises(ValueError):
            totals([[1,2],[3]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
