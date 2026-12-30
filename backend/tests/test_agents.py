"""Every curated agent scenario routes to itself and respects allergies and diet."""
import unittest

from backend.engines import agents


class AgentTests(unittest.TestCase):
    profile = {"name": "Test", "diet": "vegetarian", "trimester": 2, "allergies": ["peanut"], "birth_date": "2026-03-01"}

    def test_presets_route_to_themselves(self):
        for (stage, kind), presets in agents.P.items():
            for preset in presets:
                answer = agents.run(stage, kind, preset["prompt"], self.profile, [])
                self.assertEqual(answer["scenario"], preset["id"], preset["id"])
                if kind == "optimizer":
                    self.assertEqual(len(answer["recipes"]), 3)

    def test_allergy_and_diet_are_screened(self):
        answer = agents.run("materna", "optimizer", "morning sickness nausea", self.profile, [])
        for recipe in answer["recipes"]:
            self.assertNotIn("peanut", recipe["allergens"])
            self.assertIn(recipe["diet"], {"veg", "vegan"})

    def test_reports_raise_flags(self):
        answer = agents.run("materna", "optimizer", "dinner", self.profile, [{"report_date": "2026-11-01", "details": {"hb": 9.8}}])
        self.assertTrue(any(f["key"] == "anaemia" for f in answer["flags"]))

    def test_unknown_question_is_not_guessed(self):
        answer = agents.run("materna", "helper", "what is the capital of france", self.profile, [])
        self.assertEqual(answer["routed"], "general")


if __name__ == "__main__":
    unittest.main()
