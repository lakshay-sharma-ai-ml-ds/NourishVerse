"""Contract tests built from the organizers' saved Postman responses (postman/*.json).

These run offline. They prove that the RecipeDB adapters read the field names the live
gateway actually returns, without spending tokens.
"""
import json
from pathlib import Path
import unittest

from backend.services.culinary import normalize_recipes

ROOT = Path(__file__).resolve().parents[2]
COLLECTION = ROOT / "postman" / "RecipeDB2.postman_collection.json"


def example(name):
    data = json.loads(COLLECTION.read_text(encoding="utf-8"))
    for group in data["item"]:
        for item in group["item"]:
            if item["name"] == name:
                return json.loads(item["response"][0]["body"])
    raise KeyError(name)


def record(payload):
    return {"data": payload, "source": "RecipeDB 2", "fetchedAt": "2026-11-14T10:00:00+00:00", "status": 200,
            "endpoint": "/recipe2-api/test", "cache": "hit"}


@unittest.skipUnless(COLLECTION.exists(), "organizer Postman collection not present")
class PostmanContract(unittest.TestCase):
    def test_title_search_reads_calories_per_serving(self):
        recipes = normalize_recipes(record(example("Recipe By Title")))
        self.assertGreaterEqual(len(recipes), 5)
        first = recipes[0]
        self.assertEqual(first["id"], "2623")
        self.assertEqual(first["nutrition"]["Calories"]["basis"], "per serving")
        self.assertEqual(first["minutes"], 33)

    def test_recipe_of_day_derives_per_serving_macros_and_image(self):
        recipe = normalize_recipes(record(example("Recipe of Day")))[0]
        self.assertTrue(recipe["image"].startswith("https://"))
        self.assertIn("Protein", recipe["nutrition"])
        # "12 muffins" is not a plain number, so the whole-recipe basis is kept and labelled.
        self.assertEqual(recipe["nutrition"]["Protein"]["basis"], "whole recipe")
        self.assertEqual(recipe["steps"], [])  # Processes are verbs, not instructions

    def test_diet_flags_become_tags(self):
        recipes = normalize_recipes(record(example("Recipe By Recipe Diet")))
        self.assertIn("vegan", recipes[0]["diet"])

    def test_recipe_by_id_has_ingredients_and_steps(self):
        recipe = normalize_recipes(record(example("Recipe By Id")))[0]
        self.assertEqual(recipe["title"], "Egyptian Lentil Soup")
        self.assertTrue(recipe["ingredientsStructured"])
        self.assertIn("red lentil", [i["name"] for i in recipe["ingredients"]])
        self.assertGreaterEqual(len(recipe["steps"]), 4)
        protein = recipe["nutrition"]["Protein"]
        self.assertEqual(protein["basis"], "per serving")
        self.assertAlmostEqual(protein["value"], 49.554 / 4, places=2)

    def test_micronutrients_are_read(self):
        recipe = normalize_recipes(record(example("Recipe Micro Nutrition Info")))[0]
        for nutrient in ("Iron", "Calcium", "Folate", "Fiber", "Zinc"):
            self.assertIn(nutrient, recipe["nutrition"], nutrient)

    def test_protein_range_reads_images(self):
        recipes = normalize_recipes(record(example("Recipe By Protein Range")))
        self.assertTrue(any(r["image"] for r in recipes))


if __name__ == "__main__":
    unittest.main()
