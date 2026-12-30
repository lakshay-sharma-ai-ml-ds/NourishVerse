"""Server-side, token-conscious client for the Fork-IT campus APIs."""
from collections import deque
from datetime import datetime, timezone
import hashlib
import json
import logging
import os
from pathlib import Path
import re
from threading import Lock
import time
from urllib.parse import urlsplit

import httpx

LOG = logging.getLogger("nourishverse.foodoscope")
DEFAULT_URL = "http://cosylab.iiitd.edu.in:6969"
ROUTES = {
    "daily": ("GET", "/recipe2-api/recipe/recipeofday"),
    "title": ("GET", "/recipe2-api/recipe-bytitle/recipeByTitle"),
    "diet": ("GET", "/recipe2-api/recipe-diet/recipe-diet"),
    "calories": ("GET", "/recipe2-api/recipes-calories/calories"),
    "pair": ("GET", "/flavordb/food/by-alias"),
    "molecules": ("GET", "/flavordb/molecules_data/by-flavorProfile"),
    "bar": ("POST", "/cocktaildb/cocktailRecipe-search/myBar"),
    # Added from docs/API_REFERENCE.md and the saved Postman examples
    "details": ("GET", "/recipe2-api/search-recipe/{id}"),
    "protein": ("GET", "/recipe2-api/protein/protein-range"),
    "region": ("GET", "/recipe2-api/recipe/region-diet/region-diet"),
    "include": ("GET", "/recipe2-api/recipebyingredient/by-ingredients-categories-title"),
    "similar": ("GET", "/recipe2-api/similar-recipes/{id}"),
}

# Gateway messages from docs/STARTER_GUIDE.md section 8, mapped to actionable text.
GATEWAY_MESSAGES = (
    ("apikey is not provided", "missing_key", "The gateway did not receive the key. Check FOODOSCOPE_API_KEY in .env."),
    ("only bearer token", "rejected", "The gateway only accepts 'Authorization: Bearer <key>'."),
    ("invalid api key", "rejected", "The gateway rejected the key: check for typos, spaces or a revoked key."),
    ("not enough tokens", "quota", "Foodoscope reports no remaining tokens. Ask the event help desk for a top-up."),
    ("account not verified", "rejected", "The registering account is not verified yet. Visit the Tech Help Desk."),
)

class FoodoscopeError(Exception):
    def __init__(self, code, message, status=503):
        super().__init__(message)
        self.code = code
        self.status = status

class Foodoscope:
    def __init__(self, *, transport=None):
        self.key = os.getenv("FOODOSCOPE_API_KEY", "").strip()
        self.base = os.getenv("FOODOSCOPE_BASE_URL", DEFAULT_URL).rstrip("/")
        parsed = urlsplit(self.base)
        if parsed.scheme != "http" or not parsed.hostname or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
            raise ValueError("FOODOSCOPE_BASE_URL must be an HTTP origin.")
        self.timeout = float(os.getenv("FOODOSCOPE_TIMEOUT", "25"))
        if not 20 <= self.timeout <= 30:
            raise ValueError("Foodoscope timeout must be 20–30 seconds.")
        self.cache = Path(os.getenv("FOODOSCOPE_CACHE_DIR", ".runtime/foodoscope"))
        self.ttl = max(0, int(os.getenv("FOODOSCOPE_CACHE_TTL", "604800")))
        self.budget = max(1, int(os.getenv("FOODOSCOPE_LOCAL_TOKEN_BUDGET", "100")))
        self.cocktails = os.getenv("COCKTAILDB_TEAM_VERIFIED_18_PLUS", "false").lower() == "true"
        self.http = httpx.Client(timeout=self.timeout, follow_redirects=False, trust_env=False, transport=transport)
        self.lock = Lock()
        self.calls = deque()
        self.cooldown = 0.0
        self.last = {}

    def status(self):
        return {
            "configured": bool(self.key), "last": dict(self.last),
            "cocktailsEnabled": self.cocktails,
            "localBudget": self.budget,
        }

    def _read(self, path):
        try:
            return json.loads(path.read_text())
        except (ValueError, OSError):
            return None

    def _write(self, path, value):
        self.cache.mkdir(mode=0o700, parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as file:
            os.chmod(tmp, 0o600)
            json.dump(value, file, ensure_ascii=False)
        tmp.replace(path)

    def _request(self, name, params=None, body=None, path_id=None):
        method, route = ROUTES[name]
        if path_id is not None:
            route = route.replace("{id}", re.sub(r"[^A-Za-z0-9_-]", "", str(path_id))[:40])
        data_source = {"recipe2-api": "RecipeDB 2", "flavordb": "FlavorDB", "cocktaildb": "CocktailDB"}[route.split("/")[1]]
        identity = json.dumps([self.base, method, route, params, body], sort_keys=True)
        cache_path = self.cache / (hashlib.sha256(identity.encode()).hexdigest() + ".json")
        with self.lock:
            cached = self._read(cache_path)
            if cached and (self.ttl == 0 or time.time() - cached["epoch"] < self.ttl):
                LOG.info("%s %s 200 hit", method, route)
                return {**cached, "cache": "hit"}
            try:
                payload = self._live(name, method, route, params, body)
            except FoodoscopeError as exc:
                self.last[name] = {"state": exc.code, "at": datetime.now(timezone.utc).isoformat()}
                LOG.info("%s %s %s miss", method, route, exc.code)
                if cached and exc.code in {"unreachable", "upstream", "rate_limited", "missing_key", "local_budget", "quota"}:
                    return {**cached, "cache": "stale", "warning": str(exc)}
                raise
            now = datetime.now(timezone.utc).isoformat()
            record = {"data": payload, "source": data_source, "fetchedAt": now,
                      "status": 200, "endpoint": route, "epoch": time.time(), "cache": "miss"}
            self._write(cache_path, record)
            self.last[name] = {"state": "live", "at": now}
            LOG.info("%s %s 200 miss", method, route)
            return record

    def _live(self, name, method, route, params, body):
        if not self.key:
            raise FoodoscopeError("missing_key", "Set FOODOSCOPE_API_KEY in .env and restart the backend.")
        key_id = hashlib.sha256(self.key.encode()).hexdigest()[:24]
        counter = self.cache / f"usage-{key_id}.json"
        used = (self._read(counter) or {}).get("successful", 0)
        if used >= self.budget:
            raise FoodoscopeError("local_budget", "Local successful-call budget reached. Reuse cached results or update the budget after an organizer top-up.")
        now = time.monotonic()
        while self.calls and now - self.calls[0] >= 60:
            self.calls.popleft()
        if len(self.calls) >= 60 or now < self.cooldown:
            raise FoodoscopeError("rate_limited", "Foodoscope is rate-limited. Wait at least one minute before retrying.", 429)
        self.calls.append(now)
        kwargs = {"params": params, "headers": {"Authorization": f"Bearer {self.key}", "Accept": "application/json"}}
        if body is not None:
            kwargs["json"] = body
        try:
            response = self.http.request(method, self.base + route, **kwargs)
        except httpx.RequestError:
            raise FoodoscopeError("unreachable", "Foodoscope is unreachable. Join the IIIT Delhi event network and retry.") from None
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After", "")
            wait = int(retry_after) if re.fullmatch(r"\d{1,8}", retry_after) else 60
            self.cooldown = time.monotonic() + max(60, wait)
            raise FoodoscopeError("rate_limited", "Foodoscope asked this app to pause requests. Retry after the cooldown.", 429)
        remaining = response.headers.get("X-RateLimit-Remaining", "")
        if remaining.lstrip("-").isdigit() and int(remaining) <= 0:
            # Same behaviour as the organizers' starter client: let the 1-minute window slide.
            self.cooldown = max(self.cooldown, time.monotonic() + 61)
        if response.status_code in (400, 401, 403):
            text = response.text[:4000].lower()
            for needle, code, message in GATEWAY_MESSAGES:
                if needle in text:
                    raise FoodoscopeError(code, message)
            raise FoodoscopeError("rejected", "Foodoscope rejected the request. Check the issued key, parameters and event permissions.")
        if response.status_code != 200:
            raise FoodoscopeError("upstream", f"Foodoscope returned HTTP {response.status_code}. Retry from the campus network.")
        self._write(counter, {"successful": used + 1})
        try:
            data = response.json()
        except ValueError:
            raise FoodoscopeError("schema", "Foodoscope returned a response that could not be read as JSON.") from None
        if (not isinstance(data, (dict, list)) or
            isinstance(data, dict) and (not data or data.get("error") or data.get("success") is False)):
            raise FoodoscopeError("schema", "Foodoscope returned an unsupported response.")
        return data

    def recipes(self, mode, *, query="", page=1, low=200, high=500):
        if mode not in {"daily", "title", "diet", "calories"} or not 1 <= page <= 100:
            raise ValueError("Select a recipe search mode and a page between 1 and 100.")
        if mode == "daily":
            return self._request(mode)
        params = {"page": page, "limit": 10}
        if mode in {"title", "diet"}:
            if not query.strip():
                raise ValueError("Enter a search term.")
            params["title" if mode == "title" else "diet"] = query.strip().lower()
        else:
            if not 0 <= low <= high <= 10000:
                raise ValueError("Enter an ascending calorie range between 0 and 10,000.")
            params.update(minCalories=low, maxCalories=high)
        return self._request(mode, params)

    def details(self, recipe_id):
        """Full recipe with ingredients and instructions (listing routes omit both)."""
        return self._request("details", path_id=recipe_id)

    def similar(self, recipe_id, by="process"):
        return self._request("similar", {"by": by, "page": 1, "limit": 10}, path_id=recipe_id)

    def search(self, mode, *, query="", page=1, low=10, high=60, diet="vegetarian", region="Indian Subcontinent", exclude=""):
        """Extra RecipeDB discovery modes used by the agents."""
        paging = {"page": page, "limit": 10}
        if mode == "protein":
            return self._request("protein", {"min": max(0, low), "max": max(low, high), **paging})
        if mode == "region":
            return self._request("region", {"region": region, "diet": diet, **paging})
        if mode == "include":
            if not query.strip():
                raise ValueError("Enter an ingredient.")
            params = {"includeIngredients": query.strip().lower(), **paging}
            if exclude.strip():
                params["excludeIngredients"] = exclude.strip().lower()
            return self._request("include", params)
        return self.recipes(mode, query=query, page=page, low=low, high=high)

    def pair(self, alias):
        return self._request("pair", {"food_pair": alias.strip().casefold()})

    def molecules(self, profile, page=0):
        return self._request("molecules", {"flavor_profile": profile.strip().casefold(), "page": page, "size": 20})

    def my_bar(self, ingredients, page=1, page_size=20):
        if not self.cocktails:
            raise FoodoscopeError("age_gate", "CocktailDB requires organizer verification of every team member as 18+.", 403)
        pantry = sorted({value.strip().casefold() for value in ingredients if value.strip()})
        if not 1 <= len(pantry) <= 30 or not 1 <= page <= 100 or not 1 <= page_size <= 20:
            raise ValueError("Enter 1–30 ingredients and select a supported page.")
        paging = {"page": page, "page_size": page_size}
        return self._request("bar", params=paging, body={"ingredients": pantry})
