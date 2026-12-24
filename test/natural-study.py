"""Independent coordinate and counting checks for the two-draft study."""
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research/v2"))
from natural_input import Draft, assemble, match, spaces, state, u
from natural_collect import gold, labels, sentences, validate, read
from natural_tables import sample, rates, DRAWS
from ambiguity import alternatives, raw_words, analysis, run, retained, audit
from ambiguity_tables import compile_group


def draft(items, edits=False):
    source, refs = assemble(items)
    words = []
    for (p, s), (lo, _, _) in zip(items, refs, strict=True):
        for token in re.finditer("[a-zA-Z]+", s):
            left = lo + len(u(s[:token.start()])) // 2
            words.append([left, left + len(token[0]), p])
    return Draft(source, spaces(source) if edits else refs, {"words": words, "windows": []})


class NaturalStudy(unittest.TestCase):
    def test_utf16_move_and_manual_link(self):
        a = draft([(0, "🔬 Measured power."), (0, "A second pulse.")])
        c = draft([(0, "A second pulse."), (1, "🔬 Measured power.")])
        links = [(0, 1, 2), (1, 0, 0)]
        self.assertEqual(a.words[0][0], 3)
        known = gold(a, c, links)
        self.assertEqual(known, {0: 2, 1: 3, 2: 4, 3: 0, 4: 1})
        pairs = match(a, c, 2)
        self.assertEqual(pairs, known)
        count, misses = sentences(a, c, links, pairs, known, {3, 4})
        self.assertEqual((count["movedManual"], count["touch_manual"], count["right"], misses), (2, 1, 5, []))

    def test_unique_coordinates_only(self):
        a = draft([(0, "Same."), (1, "Same."), (2, "Other.")])
        c = draft([(0, "Same."), (1, "Other.")])
        self.assertEqual(gold(a, c, [(1, 0, 0), (2, 1, 0)]), {1: 2})
        self.assertEqual(gold(a, c, [(1, 0, 0), (2, 1, 0), (0, 1, 2)]), {})
        counts, missed = sentences(a, c, [(1, 0, 0), (2, 1, 0)], {0: 0, 1: 1}, {1: 2}, set())
        self.assertEqual((counts["missingLinks"], counts["otherLinks"], counts["wrong"]), (1, 1, 1))
        self.assertEqual(missed, [[1, 2, 1, 1, 2, 1]])

    def test_changed_gap_drops_both_endpoints(self):
        a = draft([(0, "Peak power > mean power")])
        c = draft([(0, "Peak power < mean power")])
        self.assertEqual(match(a, c, 2), {0: 0, 3: 3})
        self.assertEqual(match(a, c, 3), {})
        self.assertIsNone(match(a, c, 5))

    def test_repeated_phrase_and_paragraph_bounds(self):
        phrase = "the left arm of the detector"
        a = draft([(0, phrase), (1, phrase), (2, phrase)])
        c = draft([(0, phrase)])
        self.assertEqual(match(a, c, 6), {})
        self.assertEqual(alternatives(a, c), [{i, i + 12} for i in range(6)])
        split = draft([(0, "the left arm"), (1, "of the detector")])
        self.assertIsNone(match(a, split, 6))
        self.assertEqual(alternatives(split, c), [set() for _ in range(6)])

    def test_partial_word_and_annotation_unit(self):
        left, right = "🔬 sub-milliwatt probe.", "🔬 sub-microwatt probe."
        a, c = [draft([(0, s)], True) for s in (left, right)]
        self.assertEqual(raw_words(right, c), ["sub-microwatt", "sub-microwatt", "probe."])
        z = labels(a, c, {0: 0, 2: 2}, dict(labels=[[1], [1]], content=True))
        self.assertEqual([z["after_" + s] for s in ("total", "kept", "equal", "clean", "different")], [3, 2, 0, 1, 1])
        self.assertEqual(z["differentSurface"], 1)
        with self.assertRaises(AssertionError):
            labels(a, c, {0: 0, 1: 0}, dict(labels=[[], []], content=False))

    def test_production_classification_priority(self):
        x = [0, 90, "body", "introduction1", "quick", "long", .5, .5, "A"]
        def change(i, value):
            y = x.copy()
            y[i] = value
            return y
        self.assertEqual(state(None, x), (5, 4))
        self.assertEqual(state(x, change(7, None)), (5, 4))
        self.assertEqual(state(x, change(3, "abstract2")), (5, 5))
        self.assertEqual(state(x, change(4, "luca")), (5, 6))
        self.assertEqual(state(x, change(7, .49)), (1, 7))
        self.assertEqual(state(change(7, .49), x), (2, 7))
        self.assertEqual(state(x, change(1, 89)), (4, 8))
        self.assertEqual(state(x, change(-1, "B")), (4, 9))
        self.assertEqual(state(x, change(6, .51)), (1, 10))
        self.assertEqual(state(x, change(3, "introduction2")), (4, 11))

    def test_missing_labels_remain_unassessed(self):
        s = "Only the earlier optical pulse entered the reference cavity during calibration."
        row = dict(split="dev", part="edits", paper="sample", version=1,
                   texts=[s, s], refs=[spaces(s), spaces(s)], labels={"skip": True})
        app, = run([row])
        v = analysis(row, app, None)["trials"][1]["counts"]
        self.assertGreater(v["aligned"], 0)
        self.assertEqual((v["missingLabel"], v["labeled"], v["annotated"]), (1, 0, 0))
        app["trials"][1]["codes"][0] = 3
        with self.assertRaises(AssertionError):
            analysis(row, app, None)

    def test_zero_denominator_bootstrap(self):
        values = {x: 0 for pair in rates("edits") for x in pair}
        values["n"] = 1
        v = sample([values], "edits")["rates"]
        self.assertEqual(v["moved/scored"], dict(a=0, b=0, rate=None, lo=None, hi=None, defined=0))
        self.assertEqual(v["available/n"], dict(a=0, b=1, rate=0., lo=0., hi=0., defined=DRAWS))

    def test_bootstrap_clusters_and_skips_empty_replicates(self):
        group = [dict(paper=p, trials=[dict(counts={"wrong": w, "wrongFlag": n})])
                 for p, w, n in [("a", 3, 2), ("a", 1, 1), ("b", 0, 0)]]
        result = compile_group(group, 0)
        self.assertEqual(result["counts"]["papers"], 2)
        x = result["rates"]["wrong"]
        self.assertEqual((x["articles"], x["alerts"], x["rate"], x["lo"], x["hi"]), (1, 1, .75, .75, .75))
        self.assertTrue(0 < x["defined"] < DRAWS)

    def test_reject_changed_record(self):
        rows = read()
        rows[0]["trials"][1]["counts"]["current"] += 1
        with self.assertRaises(AssertionError):
            validate(rows)
        rows = retained()
        rows[0]["trials"][1]["csv"] = "0" * 64
        with self.assertRaises(AssertionError):
            audit(rows)


if __name__ == "__main__":
    unittest.main(verbosity=2)
