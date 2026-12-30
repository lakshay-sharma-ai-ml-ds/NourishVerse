"""Read explicit upstream fields and retain their provenance."""
from fractions import Fraction
import hashlib
import json
import math
import re
from urllib.parse import urlsplit

from .foodoscope_client import FoodoscopeError

def norm(text):
    return " ".join(re.findall(r"[^\W_]+", str(text).casefold()))

def fields(row):
    return {re.sub(r"[^a-z0-9]", "", str(key).lower()): value for key, value in row.items()}

def pick(row, *keys):
    for key in keys:
        if row.get(key) not in (None, "", "NA", "N/A", "null", "-"):
            return row[key]
    return None

def string(value):
    return str(value).strip() if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ""

def number(value):
    try:
        result = float(Fraction(string(value)))
        return result if math.isfinite(result) and 0 <= result < 10**9 else None
    except (ValueError, ZeroDivisionError, OverflowError):
        return None

def safe_url(value):
    value = string(value)
    try:
        parsed = urlsplit(value)
    except ValueError:
        return ""
    return value if parsed.scheme == "https" and parsed.hostname and not parsed.username else ""

def rows(data, marker, keys):
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict) and marker(fields(item))]
    if not isinstance(data, dict):
        return []
    row = fields(data)
    if marker(row):
        return [data]
    for key in keys:
        if isinstance(row.get(key), (list, dict)):
            result = rows(row[key], marker, keys)
            if result or row[key] == []:
                return result
    return []

def metadata(record):
    return {key: record[key] for key in ("source", "cache", "fetchedAt", "endpoint", "status", "warning") if key in record}

def ingredient(item):
    if isinstance(item, str):
        return {"name": item.strip(), "alias": "", "quantity": None, "unit": "", "state": ""}
    if not isinstance(item, dict):
        return {}
    row = fields(item)
    raw = pick(row, "quantity", "ingredientquantity", "amount")
    return {"name": string(pick(row, "ingredient", "ingredientname", "name", "originalingredient", "genericname")),
            "alias": string(pick(row, "genericname", "entityaliasreadable")),
            "quantity": number(raw), "rawQuantity": string(raw), "phrase": string(pick(row, "ingredientphrase", "phrase")),
            "unit": string(pick(row, "unit", "ingredientunit")),
            "state": string(pick(row, "state", "ingredientstate")),
            "group": string(pick(row, "category", "foodgroup"))}

NUTRIENT_UNITS = {"Calories": "kcal", "Protein": "g", "Carbohydrates": "g", "Fat": "g",
                  "Fiber": "g", "Iron": "mg", "Calcium": "mg", "Sodium": "mg",
                  "Folate": "µg", "Vitamin B12": "µg", "Vitamin D": "µg", "Iodine": "µg",
                  "Vitamin C": "mg", "Zinc": "mg", "Magnesium": "mg", "Potassium": "mg"}

# Field keys exactly as RecipeDB 2 returns them (see postman/RecipeDB2.postman_collection.json
# saved examples), after fields() strips punctuation. "Calories" is reported per serving; the
# USDA-style nutrient columns describe the whole recipe. RecipeDB labels several microgram
# columns "(g)" (for example "Folate, DFE (g)" = 116.2 for a lentil soup), so those keep µg.
RECIPEDB_ALIASES = {
    "Calories": ("calories", "caloriesnum"),
    "Protein": ("proteing", "protein"),
    "Carbohydrates": ("carbohydratebydifferenceg", "carbohydrates", "carbohydratesbydifference"),
    "Fat": ("totallipidfatg", "fat", "totallipidfat"),
    "Fiber": ("fibertotaldietaryg", "fiber"),
    "Iron": ("ironfemg", "iron"),
    "Calcium": ("calciumcamg", "calcium"),
    "Sodium": ("sodiumnamg", "sodium"),
    "Folate": ("folatedfeg", "folatetotalg", "folate"),
    "Vitamin B12": ("vitaminb12g", "vitaminb12"),
    "Vitamin D": ("vitaminDd2d3g".lower(), "vitamind"),
    "Iodine": ("iodine",),
    "Vitamin C": ("vitaminctotalascorbicacidmg", "vitaminc"),
    "Zinc": ("zincznmg", "zinc"),
    "Magnesium": ("magnesiummgmg", "magnesium"),
    "Potassium": ("potassiumkmg", "potassium"),
}
WHOLE_RECIPE_FIELDS = {"proteing", "carbohydratebydifferenceg", "totallipidfatg", "fibertotaldietaryg", "ironfemg",
                       "calciumcamg", "sodiumnamg", "folatedfeg", "folatetotalg", "vitaminb12g", "vitamindd2d3g",
                       "vitaminctotalascorbicacidmg", "zincznmg", "magnesiummgmg", "potassiumkmg"}

def nutrients(row):
    section = pick(row, "nutrition", "nutrients", "nutritionalinformation")
    facts = {**row, **(fields(section) if isinstance(section, dict) else {})}
    servings = number(pick(facts, "servings", "yields"))
    declared = string(pick(facts, "basis", "nutritionbasis")).lower()
    result = {}
    for name, conventional_unit in NUTRIENT_UNITS.items():
        aliases = RECIPEDB_ALIASES.get(name, (re.sub(r"[^a-z0-9]", "", name.lower()),))
        key = next((alias for alias in aliases if facts.get(alias) not in (None, "", "NA", "N/A", "null", "-")), None)
        if key is None:
            continue
        raw = facts[key]
        match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([\wµμ]+)?\s*", string(raw))
        if not match:
            continue
        explicit = (match[2] or "").lower().replace("μ", "µ").replace("mcg", "µg")
        unit = explicit or conventional_unit
        value = float(match[1])
        if key in WHOLE_RECIPE_FIELDS:
            if servings and servings > 0:
                result[name] = {"value": round(value / servings, 3), "unit": unit, "field": key, "basis": "per serving",
                                "derived": f"whole-recipe value ÷ {servings:g} servings", "source": "RecipeDB 2"}
            else:
                result[name] = {"value": value, "unit": unit, "field": key, "basis": "whole recipe", "source": "RecipeDB 2"}
            continue
        basis = "per serving" if declared == "per serving" or key in {"calories", "caloriesnum"} else "As reported"
        result[name] = {"value": value, "unit": unit, "field": key, "basis": basis, "source": "RecipeDB 2"}
    return result

DIET_FLAGS = (("vegan", "vegan"), ("ovolactovegetarian", "vegetarian"), ("lactovegetarian", "vegetarian"),
              ("ovovegetarian", "vegetarian"), ("pescetarian", "pescetarian"))

def diet_tags(row):
    tags = []
    for key, label in DIET_FLAGS:
        if number(row.get(key)) == 1 and label not in tags:
            tags.append(label)
    return tags

def split_steps(text):
    return [part.strip(" .;") for part in re.split(r"\s[.;]\s|\n", string(text)) if part.strip(" .;")]

def normalize_recipes(record):
    payload = record["data"]
    title_fields = ("recipetitle", "title", "recipename")
    containers = ("payload", "data", "content", "recipes", "results", "recipe", "recipeofday")
    found = rows(payload, lambda row: bool(string(pick(row, *title_fields))), containers)
    if not found:
        if payload == [] or isinstance(payload, dict) and any(fields(payload).get(k) == [] for k in containers):
            return []
        if isinstance(payload, dict) and any(isinstance(v, dict) and any(fields(v).get(k) == [] for k in containers) for v in payload.values()):
            return []
        raise FoodoscopeError("schema", "RecipeDB response has no recognized recipe records. Compare the response with the official collection.", 502)
    result = []
    envelope = fields(payload) if isinstance(payload, dict) else {}
    if isinstance(envelope.get("data"), dict):
        envelope = {**envelope, **fields(envelope["data"])}
    for raw in found:
        row = fields(raw)
        title = string(pick(row, *title_fields))
        has_single = len(found) == 1
        original = pick(row, "ingredients", "ingredientlist", "recipeingredients")
        if original is None and has_single:
            original = envelope.get("ingredients")
        items = []
        if isinstance(original, list):
            items = [ingredient(item) for item in original]
        elif isinstance(original, str):
            items = [ingredient(item) for item in original.splitlines() if item.strip()]
        valid_items = [item for item in items if item.get("name")]
        structured = isinstance(original, list) and bool(original) and len(valid_items) == len(original) and all(isinstance(i, dict) for i in original)
        upstream_id = string(pick(row, "recipeid", "id"))
        rid = upstream_id or "record-" + hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest()[:32]
        raw_steps = pick(row, "instructions", "steps", "directions", "preparation")
        if raw_steps is None and has_single:
            raw_steps = pick(envelope, "instructions", "steps", "directions")
        if isinstance(raw_steps, list):
            steps = []
            for item in raw_steps:
                text = pick(fields(item), "instruction", "instructionphrases", "step", "steps", "text", "description") if isinstance(item, dict) else item
                steps.extend(text if isinstance(text, list) else split_steps(text))
        else:  # "Processes" is a verb list such as "boil||stir", never used as preparation steps
            steps = split_steps(raw_steps)
        processes = [p for p in string(pick(row, "processes")).split("||") if p]
        tags = pick(row, "diet", "dietaryclassification", "dietaryclassifications", "diets")
        if not tags:
            tags = diet_tags(row)
        result.append({"id": rid, "title": title, "ingredients": valid_items, "ingredientsStructured": structured,
                       "steps": [step for step in steps if step], "description": string(row.get("description")),
                       "nutrition": nutrients(row), "minutes": number(pick(row, "totaltimenum", "totaltime", "totalminutes")),
                       "time": string(pick(row, "totaltime", "totalminutes")), "servings": number(pick(row, "servings", "yields")),
                       "region": string(pick(row, "subregion", "region", "regionname", "cuisine")), "method": string(pick(row, "cookingmethod", "method")) or ", ".join(dict.fromkeys(processes[:6])),
                       "utensils": string(pick(row, "utensils")).replace("||", ", "),
                       "diet": tags if isinstance(tags, list) else string(tags),
                       "image": safe_url(pick(row, "imgurl", "imageurl", "imagelink", "image")),
                       "provenance": metadata(record)})
    return list({r["id"]: r for r in result}.values())

def compounds(record):
    containers = ("data", "content", "payload", "results", "molecules")
    found = rows(record["data"], lambda row: bool(pick(row, "pubchemid", "pubchem", "commonname", "moleculename", "cid")), containers)
    return [{"id": string(pick(row, "pubchemid", "pubchem", "cid")),
             "name": string(pick(row, "commonname", "moleculename", "name", "iupacname")),
             "profile": pick(row, "flavorprofile", "flavourprofile", "femaflavorprofile"),
             "formula": string(pick(row, "molecularformula", "formula")),
             "sources": pick(row, "naturalsources", "foodsource", "naturalsource", "entities")}
            for row in map(fields, found)]
