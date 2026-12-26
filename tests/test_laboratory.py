import unittest
from app.chemistry.paths import rank_paths
from app.chemistry.splice import auto_combine, lab_examples, group_sources


class LaboratoryTests(unittest.TestCase):
    def setUp(self):
        self.rows = lab_examples()
        for row in self.rows.values():
            row["requirements"] = {"equipment": ["仪器甲"], "reagents": ["试剂甲", "试剂乙"]}
        self.limits = {"stock_equipment": ["仪器甲"], "stock_reagents": ["试剂乙", "试剂甲"],
                       "stock_solvents": ["水"], "stock_catalysts": [], "stock_inputs": ["原料甲"],
                       "max_temperature": 60}

    def plan(self):
        return auto_combine(self.rows, group_sources(self.rows, example=True), target="产物乙",
                            start="", max_hops=5, filters=self.limits, dataset="example", top_n=8)

    def test_target_only_with_intermediates_not_in_inventory(self):
        result = self.plan()
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["routes"][0]["compounds"][0], "原料甲")
        self.assertEqual(result["routes"][0]["segments"][2]["checks"][-1]["record"], "由上段提供")

    def test_stock_excludes_unavailable_and_partial_names(self):
        for kind, value in [("equipment", []), ("reagents", ["试剂甲"]), ("inputs", []),
                            ("solvents", ["水溶液"]), ("equipment", ["仪器"])]:
            with self.subTest(kind=kind):
                original = self.limits
                self.limits = self.limits | {"stock_" + kind: value}
                self.assertEqual(self.plan()["total"], 0)
                self.limits = original

    def test_equipment_missing_not_equivalent_to_none(self):
        self.limits["stock_equipment"] = []
        for r in self.rows.values():
            r["requirements"]["equipment"] = []
        self.assertFalse(self.plan()["routes"])
        for r in self.rows.values():
            r["requirements"]["equipment"] = ["无"]
        self.assertEqual(self.plan()["total"], 1)

    def test_additional_inputs_are_not_supplied_by_previous_step(self):
        self.rows[6]["reactants"].append("补充原料")
        self.assertFalse(self.plan()["routes"])
        self.limits["stock_inputs"].append("补充原料")
        self.assertTrue(self.plan()["routes"])

    def test_same_record_can_have_different_external_inputs(self):
        self.rows[1]["reactants"].append("原料乙")
        self.rows[2]["reactants"].append("另外原料")
        route = rank_paths(self.rows, [(("原料甲", "桥接前体", "核心中间体"), (1, 2))],
                           {"stock_inputs": ["原料甲", "另外原料"]}, 1)[0]
        self.assertEqual([r["status"] for r in route["segments"]], ["conflict", "met"])

    def test_unrelated_negative_is_not_equipment_evidence(self):
        self.rows[1]["requirements"]["equipment"] = ["无后处理"]
        self.assertFalse(self.plan()["routes"])

    def test_absent_metadata_blocks_only_enabled_checks(self):
        self.rows[1]["requirements"].pop("equipment")
        self.assertEqual(self.plan()["total"], 0)
        del self.limits["stock_equipment"]
        self.assertEqual(self.plan()["total"], 1)
