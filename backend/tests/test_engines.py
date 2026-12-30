from datetime import date, timedelta
import unittest

from backend.engines.safety import months_old, validate
from backend.engines.planning import groceries, optimize
from backend.services.culinary import normalize_recipes
from backend.services.foodoscope_client import FoodoscopeError

def recipe(*names, title="Screening fixture", steps=None):
    return {"id": title, "title": title, "ingredientsStructured": True, "steps": steps or ["Cook until soft."],
            "ingredients": [{"name": n, "quantity": 2, "unit": "cup"} for n in names],
            "minutes": 20, "servings": 2, "diet": "", "nutrition": {}}

class SafetyTests(unittest.TestCase):
    def test_hazard_is_blocked(self):
        self.assertEqual(validate(recipe("raw egg"), {"stage":"materna"})["state"], "BLOCK")
        self.assertEqual(validate(recipe("groundnuts"), {"stage":"materna", "allergies":["peanuts"]})["state"], "BLOCK")
        self.assertEqual(validate(recipe("wine"), {"stage":"materna"})["state"], "BLOCK")
        self.assertEqual(validate(recipe("rice"), {"stage":"materna", "restrictions":["rice"]})["state"], "BLOCK")

    def test_missing_preparation_is_review(self):
        item = recipe("rice")
        item["steps"] = []
        result = validate(item, {"stage": "materna"})
        self.assertEqual(result["state"], "REVIEW")

    def test_infant_gate_and_reactions(self):
        profile = {"stage":"tinybites","birth_date":date.today()-timedelta(days=150),"ready":True,"complementary":True}
        item = recipe("pear", steps=["Cook and blend until smooth."])
        self.assertEqual(validate(item,profile,introduced=["pear"])["state"],"BLOCK")
        profile["birth_date"] = date.today()-timedelta(days=225)
        self.assertEqual(validate(item,profile,introduced=["pear"])["state"],"PASS")
        self.assertEqual(validate(item,{**profile,"ready":False},introduced=["pear"])["state"],"REVIEW")
        self.assertEqual(validate(item,profile,reactions=["pear"],introduced=["pear"])["state"],"BLOCK")
        self.assertEqual(validate(recipe("honey"),profile)["state"],"BLOCK")
        self.assertEqual(validate(recipe("whole grapes"),profile)["state"],"BLOCK")

    def test_month_age_on_month_end(self):
        self.assertEqual(months_old(date(2025,8,31),date(2026,2,27)),5)
        self.assertEqual(months_old(date(2025,8,31),date(2026,2,28)),6)

class PlanningTests(unittest.TestCase):
    def test_optimizer_excludes_block_and_review(self):
        def checked(name, state):
            return {**recipe("rice",title=name),"safety":{"state":state}}
        bad = [checked("block", "BLOCK"), checked("review", "REVIEW")]
        self.assertEqual(optimize([bad],[set()],set()),[])
        options = optimize([[*bad,checked("pass","PASS")],[checked("another","PASS")]], [set(),set()], {"rice"})
        self.assertEqual([r["id"] for r in options[0]["recipes"]],["pass","another"])
        self.assertEqual(options[0]["ingredientsToBuy"],0)
        self.assertEqual(options[0]["sharedUses"],1)

    def test_groceries_scale_and_merge(self):
        value = groceries([{"recipe":recipe("rice"),"portions":1},{"recipe":recipe("rice"),"portions":2}])
        self.assertEqual(value[0]["quantity"],3)

    def test_no_guessing_from_missing_recipe_fields(self):
        r = normalize_recipes({"data":{"data":[{"Recipe_title":"Test","Recipe_id":20,"Calories":"100"}]}})[0]
        self.assertEqual(r["id"],"20")
        self.assertIsNone(r["servings"])
        # RecipeDB 2 documents "Calories" per serving (see the saved Recipe of Day example).
        self.assertEqual(r["nutrition"]["Calories"]["basis"],"per serving")
        self.assertEqual(r["ingredients"],[])
        with self.assertRaises(FoodoscopeError):
            normalize_recipes({"data":{"unexpected":True}})
