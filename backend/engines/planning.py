from collections import defaultdict
from itertools import product
from math import sqrt

from ..services.culinary import norm, number

def ingredients(recipe):
    return {norm(item["name"]) for item in recipe["ingredients"]}

def similarity(left, right):
    union = left | right
    return round(len(left & right) / len(union), 3) if union else None

def groceries(items):
    rows = {}
    for item in items:
        recipe = item["recipe"]
        multiplier = float(item["portions"]) / recipe["servings"] if recipe["servings"] else None
        for data in recipe["ingredients"]:
            unit = norm(data["unit"])
            key = (norm(data["name"]), unit)
            row = rows.setdefault(key, {"name": data["name"], "unit": unit, "quantity": 0.0, "unknown": 0, "uses": 0})
            row["uses"] += 1
            if multiplier is None or data["quantity"] is None or not unit:
                row["unknown"] += 1
            else:
                row["quantity"] += multiplier * data["quantity"]
    return [{"key": "|".join(key), **row, "quantity": round(row["quantity"], 3) if row["quantity"] else None}
            for key, row in sorted(rows.items())]

def optimize(all_candidates, priorities, pantry):
    """Exhaustive bounded discrete optimization over individually screened pools."""
    groups = [[r for r in group if r["safety"]["state"] == "PASS"][:8] for group in all_candidates]
    if not groups or any(not group for group in groups):
        return []
    weights = {"Nutrition first": (5, 1, 1, 1), "Preference first": (1, 5, 1, 1),
               "Fewest purchases": (1, 1, 6, 2)}
    def metrics(bundle):
        names = [ingredients(recipe) for recipe in bundle]
        distinct = set().union(*names)
        purchases = len(distinct - pantry)
        shared = sum(map(len, names)) - len(distinct)
        protein = sum(min(r["nutrition"].get("Protein", {}).get("value", 0) / 30, 1)
                      for r in bundle if r["nutrition"].get("Protein", {}).get("basis") == "per serving")
        preferred = sum(len(ings & want) for ings, want in zip(names, priorities))
        minutes = sum(r.get("minutes") if r.get("minutes") is not None else 90 for r in bundle)
        return protein, preferred, purchases, shared, minutes
    scored = [(bundle, metrics(bundle)) for bundle in product(*groups)]
    solutions = []
    seen = set()
    for label, (nutrient, preference, cost_proxy, complexity) in weights.items():
        def utility(candidate):
            p, f, buy, shared, mins = candidate[1]
            return nutrient*p + preference*f - cost_proxy*buy + shared - complexity*mins/60
        available = [b for b in scored if tuple(r["id"] for r in b[0]) not in seen]
        if not available:
            break
        bundle, values = max(available, key=utility)
        if label == "Nutrition first" and values[0] == 0:
            label = "Balanced shortlist"
        seen.add(tuple(r["id"] for r in bundle))
        solutions.append({"strategy": label, "recipes": bundle, "ingredientsToBuy": values[2],
                          "sharedUses": values[3], "preferredMatches": values[1],
                          "objective": round(utility((bundle, values)), 3)})
    return solutions

def candidate_alternatives(original, pool):
    baseline = ingredients(original)
    return sorted(
        [{"id": row["id"], "title": row["title"], "sharedIngredients": sorted(ingredients(row) & baseline),
          "similarity": similarity(baseline, ingredients(row)), "safety": row["safety"]}
         for row in pool if row["id"] != original["id"] and ingredients(row) & baseline],
        key=lambda row: (row["safety"]["state"] == "PASS", row["similarity"] or 0), reverse=True)[:6]
