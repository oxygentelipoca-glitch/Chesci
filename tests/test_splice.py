import unittest
from unittest.mock import patch

from app.chemistry.splice import (
    SpliceError, catalogue, combine, examples, group_sources, transferable,
)


class SpliceTests(unittest.TestCase):
    def setUp(self):
        self.rows = examples()
        self.options = dict(source_a="demo:a", source_b="demo:b", intermediate=None,
                            target="产物乙", start="原料甲", max_hops=5,
                            filters={}, dataset="example", top_n=8)

    def plan(self, **options):
        papers = group_sources(self.rows, example=True)
        return combine(self.rows, papers, **(self.options | options))

    def test_real_cut_keeps_prefix_and_suffix(self):
        plan = self.plan(intermediate="核心中间体")
        self.assertEqual(plan["total"], 1)
        route = plan["routes"][0]
        self.assertEqual([s["id"] for s in route["segments"]], [1, 2, 6, 7])
        self.assertEqual([s["side"] for s in route["segments"]], ["A", "A", "B", "B"])
        self.assertEqual(route["junction"], {"intermediate": "核心中间体", "split_after": 2})
        self.assertEqual(route["yield_range"], (55.08, 55.08))
        self.assertTrue(route["contains_example"])
        self.assertNotIn("side", self.rows[1])
        self.assertEqual(self.plan(max_hops=3)["total"], 0)

    def test_auto_and_pinned_point_before_limit(self):
        answer = self.plan(filters={"min_yield": 52})
        self.assertEqual([x["status"] for x in answer["routes"]], ["met", "conflict"])
        self.assertEqual([x["junction"]["split_after"] for x in answer["routes"]], [2, 1])
        with patch("app.chemistry.paths.MAX_PATHS", 1):
            route = self.plan(intermediate="桥接前体", top_n=1)["routes"][0]
        self.assertEqual([s["id"] for s in route["segments"]], [1, 5, 6, 7])

    def test_require_both_sides_and_correct_direction(self):
        self.assertEqual(self.plan(target="产物甲")["total"], 0)
        self.assertEqual(self.plan(start="原料乙")["total"], 0)
        self.assertEqual(self.plan(source_a="demo:b", source_b="demo:a")["total"], 0)
        for path in self.plan(start="")["routes"]:
            self.assertRegex("".join(s["side"] for s in path["segments"]), "^A+B+$")
        for args in [dict(source_a="demo:b"), dict(source_b="missing"),
                     dict(intermediate="产物乙"), dict(intermediate="共同前体")]:
            with self.assertRaises(SpliceError):
                self.plan(**args)

    def test_exclude_third_paper_and_alternating_side(self):
        self.rows[2]["example_key"] = "demo:b"
        self.rows[5]["example_key"] = "demo:c"
        self.rows[6]["example_key"] = "demo:a"
        self.assertEqual(self.plan()["total"], 0)  # A B A B is not a splice
        self.rows[2]["example_key"] = "demo:c"
        self.assertEqual(self.plan()["total"], 0)

    def test_join_needs_specific_name_and_known_data(self):
        for token in ["化合物 1a", "(2b)", "Compound 12", "中间体2", "Ⅰ", "unknown", "3"]:
            self.assertFalse(transferable(token))
        for i in (2, 5):
            self.rows[i]["products"] = ["化合物 1a"]
        self.rows[6]["reactants"] = ["化合物 1a"]
        self.assertEqual(self.plan()["total"], 1)
        with self.assertRaises(SpliceError):
            self.plan(intermediate="化合物 1a")
        self.rows[5]["yield_"] = None
        self.assertIsNone(self.plan()["routes"][0]["yield_range"])

    def test_group_by_doi_or_document_not_title_or_scheme(self):
        sample = self.rows[1] | {"simulated": False}
        rows = {
            1: sample | {"literature_doi": "10.1234/Example", "source_file": "a.pdf"},
            2: sample | {"literature_doi": "https://doi.org/10.1234/example", "source_file": "z.pdf"},
            3: sample | {"source_file": "same.pdf", "source_sha256": "a" * 64},
            4: sample | {"source_file": "same.pdf", "source_sha256": "b" * 64},
            5: sample | {"source_file": ""},
            6: self.rows[6],
            7: sample | {"source_file": "a.pdf"},
            8: sample | {"source_file": "other.pdf", "ambiguous_source": True},
        }
        groups = group_sources(rows)
        self.assertEqual(len(groups), 3)
        self.assertEqual(groups["doi:10.1234/example"]["records"], [1, 2])
        self.assertEqual(catalogue(rows, groups)[0]["outputs"], ["桥接前体"])
