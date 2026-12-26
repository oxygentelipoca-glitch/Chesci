import unittest

from app.chemistry.splice import SpliceError, auto_combine, group_sources, lab_examples


class LabSpliceTests(unittest.TestCase):
    def setUp(self):
        self.rows = lab_examples()

    def search(self, filters, **kwargs):
        params = dict(start="原料甲", target="产物乙", max_hops=5, top_n=8, dataset="example")
        return auto_combine(self.rows, group_sources(self.rows, example=True),
                            filters=filters, **(params | kwargs))

    def test_choose_papers_and_cut_then_rank(self):
        result = self.search({"max_temperature": 60})
        self.assertEqual(result["total"], 1)
        summary = result["screening"]
        self.assertEqual((summary["examined"], summary["conflict"], summary["unknown"]), (4, 2, 1))
        path = result["routes"][0]
        self.assertEqual(path["junction"], {"split_after": 2, "intermediate": "核心中间体"})
        self.assertEqual([s["side"] for s in path["segments"]], ["A", "A", "B", "B"])
        self.assertEqual(path["splice"]["source_a"]["id"], "demo:a")
        relaxed = self.search({"max_temperature": 95}, top_n=1)
        self.assertEqual(relaxed["total"], 3)
        self.assertEqual(len(relaxed["routes"]), 1)
        self.assertEqual(relaxed["routes"][0]["splice"]["source_a"]["title"], "模拟论文丙")

    def test_bounds_no_unknown_or_conflicting_results(self):
        self.assertEqual(self.search({"max_temperature": 25})["routes"], [])
        self.assertEqual(self.search({"max_time_hours": 1})["routes"], [])
        self.assertEqual(self.search({"max_temperature": 60, "min_yield": 56})["routes"], [])
        self.rows[1]["conditions_summary"][0]["temperature"] = "0–50 °C"
        self.assertEqual(self.search({"max_temperature": 60, "min_temperature": 0})["total"], 1)
        self.assertEqual(self.search({"max_temperature": 60, "min_temperature": 1})["total"], 0)
        self.rows[1]["conditions_summary"][0]["temperature"] = "未记录"
        self.assertEqual(self.search({"max_temperature": 60})["total"], 0)

    def test_inventory_is_exact_and_complete(self):
        limit = {"max_temperature": 60, "allowed_solvents": ["水"], "catalyst": "without"}
        self.assertEqual(self.search(limit)["total"], 1)
        c = self.rows[1]["conditions_summary"][0]
        for value in ["含水混合物", "水, 乙醇", None, "未记录", "水；未记录"]:
            c["solvents"] = value
            self.assertEqual(self.search(limit)["total"], 0)
        c["solvents"] = "水；乙醇"
        limit["allowed_solvents"].append("乙醇")
        self.assertEqual(self.search(limit)["total"], 1)
        c["catalysts"] = ""
        self.assertFalse(self.search(limit)["routes"])
        c["catalysts"] = "试剂甲"
        self.assertFalse(self.search(limit)["routes"])
        del limit["catalyst"]
        self.assertFalse(self.search(limit | {"allowed_catalysts": ["试剂"]})["routes"])
        self.assertTrue(self.search(limit | {"allowed_catalysts": ["试剂甲"]})["routes"])

    def test_no_switching_back_or_third_paper(self):
        self.rows[6]["example_key"] = "demo:c"
        self.assertFalse(self.search({"max_temperature": 60})["routes"])
        self.rows[6]["example_key"] = "demo:a"
        self.rows[7]["example_key"] = "demo:a"
        self.assertFalse(self.search({"max_temperature": 60})["routes"])

    def test_invalid_lab(self):
        for values in [{}, {"min_yield": 50}, {"solvent": "any"}, {"allowed_catalysts": [" "]},
                       {"min_temperature": 25, "max_temperature": 0}]:
            with self.assertRaises(SpliceError):
                self.search(values)

    def test_unbound_start_still_requires_one_transfer(self):
        paths = self.search({"max_temperature": 60}, start="")["routes"]
        self.assertTrue(paths)
        for path in paths:
            self.assertRegex("".join(s["side"] for s in path["segments"]), "^A+B+$")
            self.assertEqual(path["status"], "met")
            self.assertNotEqual(path["splice"]["source_a"]["id"], path["splice"]["source_b"]["id"])
