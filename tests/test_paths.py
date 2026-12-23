import unittest
from unittest.mock import patch

from app.chemistry.paths import compound, rank_paths, trace


def row(i, reactants, products, yield_="80%", temperature="45 °C"):
    return {"id": i, "reactants": reactants, "products": products, "yield_": yield_,
            "conditions_summary": [{"temperature": temperature}]}


class PathTests(unittest.TestCase):
    def setUp(self):
        self.rows = {
            1: row(1, ["A", "Q"], ["B"]),
            2: row(2, ["B"], ["C"], "70–80%"),
            3: row(3, ["C"], ["D"]),
            4: row(4, ["C"], ["B"]),  # cycle
            5: row(5, ["A"], ["C"]),  # direct only
            6: row(6, ["B2"], ["C"]),  # not B
            7: row(7, ["Q"], ["Q"]),  # self
        }

    def test_exact_direction_additional_inputs_and_cycles(self):
        paths, direct, frontier, capped = trace(self.rows, "C", "A", 5)
        self.assertEqual(paths, [(("A", "B", "C"), (1, 2))])
        self.assertEqual(direct, {5})
        self.assertEqual(frontier, {"B", "A", "B2"})
        self.assertFalse(capped)
        self.assertFalse(trace(self.rows, "A", "C", 5)[0])
        path = rank_paths(self.rows, paths, {}, 1)[0]
        self.assertEqual(path["segments"][0]["other_inputs"], ["Q"])
        self.assertEqual(path["status"], "unfiltered")
        self.assertEqual(path["yield_range"], (56, 64))

    def test_reject_shortcuts_and_dependencies_on_future_products(self):
        # Do not turn A -> C + B -> C into an extra route to C.
        self.rows[1] = row(1, ["A"], ["B", "C"])
        self.assertFalse(trace(self.rows, "C", "A", 5)[0])
        # A + C -> B cannot supply the precursor of C without C itself.
        self.rows[1] = row(1, ["A", "C"], ["B"])
        self.assertFalse(trace(self.rows, "C", "A", 5)[0])

    def test_unbound_start_and_depth_limit(self):
        short = trace(self.rows, "D", "", 2)[0]
        self.assertTrue(short)
        self.assertTrue(all(len(ids) == 2 for _, ids in short))
        long = trace(self.rows, "D", "A", 3)[0]
        self.assertEqual({ids for _, ids in long}, {(5, 3), (1, 2, 3)})

    def test_unknown_yield_and_threshold_boundaries(self):
        paths = trace(self.rows, "C", "A", 3)[0]
        for limit, expected in [(56, "met"), (60, "unknown"), (64, "unknown"), (65, "conflict")]:
            path = rank_paths(self.rows, paths, {"min_yield": limit}, 1)[0]
            self.assertEqual(path["status"], expected)
        for variant in [dict(yield_=None), dict(products=["B", "Z"]), dict(yield_="not reported")]:
            rows = self.rows | {1: self.rows[1] | variant}
            path = rank_paths(rows, paths, {"min_yield": 10}, 1)[0]
            self.assertIsNone(path["yield_range"])
            self.assertEqual(path["status"], "unknown")

    def test_rank_all_before_limiting_and_keep_parallel_references(self):
        self.rows[2] = row(2, ["B"], ["C"], "99%", "120 °C")
        self.rows[8] = row(8, ["B"], ["C"], "99%", "回流")
        self.rows[9] = row(9, ["B"], ["C"], "65%")
        paths = trace(self.rows, "C", "A", 3)[0]
        ranked = rank_paths(self.rows, paths, {"max_temperature": 80}, 3)
        self.assertEqual([r["status"] for r in ranked], ["met", "unknown", "conflict"])
        self.assertEqual(rank_paths(self.rows, paths, {"max_temperature": 80}, 1)[0]["segments"][1]["id"], 9)

    def test_compound_identity_and_caps(self):
        self.assertEqual(compound(" 2,4-二甲基  "), "2,4-二甲基")
        self.assertNotEqual(compound("CO"), compound("Co"))
        self.assertFalse(any(compound(v) for v in [None, "未知产物", "?", "-", "unknown"]))
        with patch("app.chemistry.paths.MAX_EXPANSIONS", 1):
            self.assertTrue(trace(self.rows, "D", "", 3)[-1])
        with patch("app.chemistry.paths.MAX_PATHS", 1):
            paths, _, _, limited = trace(self.rows, "D", "", 3)
            self.assertTrue(limited)
            self.assertEqual(len(paths), 1)
