"""PostgreSQL integration tests. Point NV_TEST_DATABASE_URL at a disposable database."""
from datetime import date, timedelta
import os
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

import httpx
from fastapi.testclient import TestClient

TEST_DATABASE = os.getenv("NV_TEST_DATABASE_URL")
ORIGIN = os.getenv("PUBLIC_ORIGIN", "http://127.0.0.1:8000")
HEADERS = {"Origin": ORIGIN}

@unittest.skipUnless(TEST_DATABASE, "Set NV_TEST_DATABASE_URL to run persistence tests.")
class WorkflowTests(unittest.TestCase):
    def test_full_workflow(self):
        from backend import db, main
        from backend.services.foodoscope_client import Foodoscope

        def upstream(request):
            if request.url.path.endswith("myBar"):
                return httpx.Response(200, json={"success": True, "payload": [
                    {"Cocktail_ID": 1, "Cocktail_Title": "Test result", "is_exact_makeable": True}]})
            if request.url.path.endswith("by-flavorProfile"):
                return httpx.Response(200, json={"content": [{"pubchem_id": 123, "common_name": "Test compound", "flavor_profile": "test"}]})
            return httpx.Response(200, json={"data": [
                {"Recipe_id": "test-" + uuid4().hex, "Recipe_title": "Test rice record",
                 "Ingredients": [{"Ingredient": "rice", "Quantity": "2", "Unit": "cups"}],
                 "Servings": 4, "Total_time": 20, "Instructions": "Boil until soft.",
                 "Nutrition": {"Basis": "per serving", "Calories": "100", "Protein": "3 g"}},
                {"Recipe_id": "test-" + uuid4().hex, "Recipe_title": "Test raw egg record",
                 "Ingredients": [{"Ingredient": "raw egg", "Quantity": 2, "Unit": "item"}],
                 "Servings": 1, "Instructions": "Serve raw."},
            ]})

        with tempfile.TemporaryDirectory() as cache, patch.dict(os.environ, {
            "FOODOSCOPE_API_KEY": "contract-only", "FOODOSCOPE_CACHE_DIR": cache,
            "COCKTAILDB_TEAM_VERIFIED_18_PLUS": "true"
        }), patch.object(db, "DATABASE_URL", TEST_DATABASE):
            client = Foodoscope(transport=httpx.MockTransport(upstream))
            self.addCleanup(client.http.close)
            with patch.object(main, "FOOD", client), TestClient(main.app, base_url=ORIGIN) as browser:
                self.assertTrue(browser.get("/api/health").json()["database"])
                self.assertEqual(browser.get("/api/me").status_code, 401)
                email = f"test-{uuid4().hex}@example.test"
                password = "integration-test-passphrase"
                def call(method, path, payload, expected=200):
                    result = browser.request(method, "/api"+path, json=payload, headers=HEADERS)
                    self.assertEqual(result.status_code, expected, result.text)
                    return result.json()
                self.assertEqual(browser.post("/api/materna/register", json={}).status_code, 403)
                recovery = call("POST", "/materna/register", {"email":email,"password":password,"name":"Test adult","consent":True})["recovery"]
                owned = call("PUT", "/profiles/materna", {"name":"Test adult","trimester":2,"sensitive_consent":True})
                pid = owned["id"]
                infant = call("PUT", "/profiles/tinybites", {"name":"Test infant","birth_date":str(date.today()-timedelta(days=260)),"legal_caregiver":True,"ready":True,"complementary":True,"sensitive_consent":True})
                result = browser.get(f"/api/recipes/{pid}?mode=daily").json()
                good, bad = result["recipes"]
                self.assertEqual((good["safety"]["state"],bad["safety"]["state"]),("PASS","BLOCK"))
                self.assertEqual(browser.get(f"/api/recipes/{pid}?mode=daily").json()["provenance"]["cache"],"hit")
                day = date.today().isoformat()
                self.assertTrue(browser.get(f"/api/recipe/{pid}/{good['id']}").is_success)
                call("PUT",f"/recipe/{pid}/{good['id']}/favorite",{})
                self.assertEqual(len(browser.get(f"/api/library/{pid}?saved=true").json()),1)
                meal_day = {"day":day,"meal":"Dinner","portions":2}
                call("POST",f"/plan/{pid}",{**meal_day,"recipe":bad["id"]},422)
                call("POST",f"/plan/{pid}",{**meal_day,"recipe":good["id"]})
                groceries = browser.get(f"/api/grocery/{pid}?week={day}").json()
                self.assertEqual(groceries["items"][0]["quantity"],1)
                choices = call("POST","/optimize",{"profiles":[pid],"pantry":["rice"]})
                self.assertEqual(choices["solutions"][0]["ingredientsToBuy"],0)
                call("POST",f"/journal/{infant['id']}", {"kind":"introduction","day":day,"item":"pear","group":"Fruit","preparation":"Smooth","outcome":"Tolerated"})
                self.assertEqual(len(browser.get(f"/api/journal/{infant['id']}").json()),1)
                self.assertTrue(browser.get("/api/flavor?mode=molecules&q=sweet-like").json()["compounds"])
                self.assertTrue(call("POST","/cocktails",{"ingredients":["vodka"]})["results"])
                call("POST","/logout",{})
                self.assertEqual(browser.get("/api/me").status_code,401)
                call("POST","/materna/login",{"email":email,"password":"incorrect-password"},401)
                call("POST","/materna/recover",{"email":email,"password":password+"-new","recovery":recovery})
                call("POST","/materna/login",{"email":email,"password":password+"-new"})
                call("POST","/account/delete",{"password":password+"-new"})
                self.assertEqual(browser.get("/api/me").status_code,401)
