import unittest
from engine import evaluate_plan, plan_schema, scripted_council

class TinyWorldTests(unittest.TestCase):
    def test_valid_plan(self):
        score = evaluate_plan({"clinic": 40, "water": 30, "market": 30, "lab": 0})
        self.assertTrue(score["success"])
        self.assertEqual(score["violations"], 0)
        self.assertEqual(score["used"], 100)

    def test_over_budget(self):
        self.assertFalse(evaluate_plan({"clinic": 40, "water": 30, "market": 50, "lab": 20})["success"])

    def test_critical_shortfall(self):
        score = evaluate_plan({"clinic": 20, "water": 30, "market": 50, "lab": 0})
        self.assertFalse(score["success"])
        self.assertFalse(score["critical_met"])

    def test_negative_and_over_demand(self):
        score = evaluate_plan({"clinic": 80, "water": 30, "market": -10, "lab": 0})
        self.assertGreater(score["violations"], 0)

    def test_invalid_types_not_accepted(self):
        self.assertFalse(evaluate_plan({"clinic": True, "water": 30, "market": 30, "lab": 0})["success"])

    def test_demo_is_valid_but_scripted(self):
        dialogue, plan = scripted_council()
        self.assertEqual(len(dialogue), 3)
        self.assertTrue(evaluate_plan(plan)["success"])

    def test_schema_fields(self):
        self.assertEqual(set(plan_schema()["required"]), {"clinic","water","market","lab","explanation"})

if __name__ == "__main__":
    unittest.main()
