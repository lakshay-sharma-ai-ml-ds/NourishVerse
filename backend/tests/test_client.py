import json
import os
import tempfile
import unittest
from unittest.mock import patch

import httpx

from backend.services.foodoscope_client import Foodoscope, FoodoscopeError

class ContractTests(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.env = self.enterContext(patch.dict(os.environ, {"FOODOSCOPE_API_KEY":"test-only-key",
            "FOODOSCOPE_CACHE_DIR":root,"FOODOSCOPE_LOCAL_TOKEN_BUDGET":"100","FOODOSCOPE_CACHE_TTL":"3600",
            "FOODOSCOPE_BASE_URL":"http://cosylab.iiitd.edu.in:6969","COCKTAILDB_TEAM_VERIFIED_18_PLUS":"true"}))
        self.requests = []
        self.response = httpx.Response(200,json={"data":[]})
        self.client = Foodoscope(transport=httpx.MockTransport(self.handler))
        self.addCleanup(self.client.http.close)

    def handler(self, request):
        self.requests.append(request)
        self.assertEqual(request.headers["authorization"],"Bearer test-only-key")
        self.assertEqual(request.url.scheme,"http")
        self.assertEqual(request.url.port,6969)
        return self.response

    def test_recipe_query_and_local_cache(self):
        args = {"query":"paneer","page":1}
        self.assertEqual(self.client.recipes("title",**args)["cache"],"miss")
        self.assertEqual(self.client.recipes("title",**args)["cache"],"hit")
        self.assertEqual(len(self.requests),1)
        self.assertEqual(self.requests[0].url.path,"/recipe2-api/recipe-bytitle/recipeByTitle")
        self.assertEqual(dict(self.requests[0].url.params),{"page":"1","limit":"10","title":"paneer"})

    def test_recipe_and_flavor_examples(self):
        self.client.recipes("daily")
        self.client.recipes("diet",query="vegan")
        self.client.recipes("calories")
        self.client.pair("mango")
        self.client.molecules("sweet-like")
        expected = [
            ("/recipe2-api/recipe/recipeofday",{}),
            ("/recipe2-api/recipe-diet/recipe-diet",{"page":"1","limit":"10","diet":"vegan"}),
            ("/recipe2-api/recipes-calories/calories",{"page":"1","limit":"10","minCalories":"200","maxCalories":"500"}),
            ("/flavordb/food/by-alias",{"food_pair":"mango"}),
            ("/flavordb/molecules_data/by-flavorProfile",{"flavor_profile":"sweet-like","page":"0","size":"20"}),
        ]
        self.assertEqual([(req.url.path,dict(req.url.params)) for req in self.requests],expected)

    def test_cocktail_contract_and_gate(self):
        self.client.my_bar(["Vodka","lime juice"],2)
        r = self.requests[0]
        self.assertEqual(r.method,"POST")
        self.assertEqual(r.url.path,"/cocktaildb/cocktailRecipe-search/myBar")
        self.assertEqual(dict(r.url.params),{"page":"2","page_size":"20"})
        self.assertEqual(json.loads(r.content),{"ingredients":["lime juice","vodka"]})
        self.client.cocktails=False
        with self.assertRaisesRegex(FoodoscopeError,"organizer verification"):
            self.client.my_bar(["Vodka","lime juice"],2)
        self.assertEqual(len(self.requests),1)

    def test_429_no_retry_inside_cooldown(self):
        self.response = httpx.Response(429,headers={"Retry-After":"75"})
        for query in ("rice","soup"):
            with self.assertRaises(FoodoscopeError) as ctx:
                self.client.recipes("title",query=query)
            self.assertEqual(ctx.exception.code,"rate_limited")
        self.assertEqual(len(self.requests),1)

    def test_missing_key_no_network(self):
        self.client.key=""
        with self.assertRaises(FoodoscopeError) as ctx:
            self.client.recipes("daily")
        self.assertEqual(ctx.exception.code,"missing_key")
        self.assertFalse(self.requests)
