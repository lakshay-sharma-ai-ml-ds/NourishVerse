"""Demo journal generator: realistic 14-day histories so judges see live dashboards.

Seeded rows are ordinary journal entries tagged ``"demo": true`` and can be cleared from
Profile & settings. Nothing is seeded automatically.
"""
from datetime import date, timedelta
import random

from .knowledge import INFANT_RECIPES, MATERNAL_RECIPES

NUTRI = ("kcal", "protein", "carbs", "fat", "fiber", "iron", "calcium", "folate", "vitc", "omega3", "zinc")


def _meal(recipe_key, recipe, slot, portions, rng):
    jitter = rng.uniform(0.85, 1.15) * portions
    metrics = {k: round(recipe.get(k, 0) * jitter, 2) for k in NUTRI if k in recipe}
    return {"kind": "meal", "item": recipe["name"], "group": slot, "value": round(portions, 2), "metrics": metrics,
            "recipe_key": recipe_key, "demo": True, "note": "", "preparation": recipe.get("texture", ""), "outcome": "", "unit": "portion"}


def maternal(profile, days=14, today=None, seed=7):
    rng = random.Random(seed)
    today = today or date.today()
    slots = {
        "Breakfast": ["ragi-date-porridge", "palak-moong-chilla", "lemon-ginger-poha", "egg-bhurji-wrap", "coconut-upma"],
        "Lunch": ["rajma-brown-rice", "methi-thepla", "paneer-bajra-roti", "chana-palak"],
        "Snack": ["steamed-sprout-chaat", "amla-beet-smoothie", "makhana-trail", "hung-curd-berries", "jeera-buttermilk", "methi-flax-laddoo"],
        "Dinner": ["masoor-khichdi", "tofu-millet-pulao", "lauki-chana-jowar", "jeera-dalia", "chana-palak", "baked-fish-quinoa"],
    }
    diet = profile.get("diet") or "any"
    allowed = lambda k: diet == "any" or (diet == "vegetarian" and MATERNAL_RECIPES[k]["diet"] in {"veg", "vegan"}) or (diet == "vegan" and MATERNAL_RECIPES[k]["diet"] == "vegan") or (diet == "eggetarian" and MATERNAL_RECIPES[k]["diet"] != "fish")
    entries = []
    weight = profile.get("current_weight_kg") or 62.0
    for offset in range(days - 1, -1, -1):
        day = today - timedelta(days=offset)
        trend = (days - offset) / days  # adherence improves over the fortnight
        for slot, keys in slots.items():
            options = [k for k in keys if allowed(k)] or keys
            if slot == "Snack" and rng.random() > 0.55 + 0.4 * trend:
                continue
            if offset == 0 and slot == "Dinner":
                continue  # "today" is still in progress
            key = rng.choice(options)
            entries.append({"day": day, **_meal(key, MATERNAL_RECIPES[key], slot, rng.choice([1, 1, 1, 1.5]), rng)})
            if slot == "Snack" and rng.random() < 0.5:
                key2 = rng.choice(options)
                entries.append({"day": day, **_meal(key2, MATERNAL_RECIPES[key2], "Snack", 1, rng)})
        sides = [("Phulka roti (2) with ghee", "Lunch", dict(kcal=230, protein=6, carbs=36, fat=7, fiber=4, iron=1.8, calcium=30, folate=30, zinc=1.0)),
                 ("Glass of milk (250 ml)", "Dinner" if offset else "Breakfast", dict(kcal=150, protein=8, carbs=12, fat=8, calcium=300, folate=12, zinc=1.0)),
                 ("Seasonal fruit (guava / orange)", "Snack", dict(kcal=80, protein=1.5, carbs=18, fiber=4, vitc=60, folate=40, iron=0.3, calcium=20))]
        for name, slot, metrics in sides:
            if offset == 0 and slot == "Dinner":
                continue
            if rng.random() < 0.85:
                entries.append({"day": day, "kind": "meal", "item": name, "group": slot, "value": 1, "unit": "portion", "recipe_key": "",
                                "metrics": {k: round(v * rng.uniform(.9, 1.1), 2) for k, v in metrics.items()}, "demo": True, "note": "", "preparation": "", "outcome": ""})
        glasses = rng.randint(6, 9) + (1 if trend > .5 else 0) if offset else 5
        entries.append({"day": day, "kind": "water", "item": "Water", "value": glasses, "unit": "glasses", "metrics": {"glasses": glasses}, "demo": True})
        mood = max(1, min(5, round(2.6 + 2 * trend + rng.uniform(-1, 1))))
        vitals = {"mood": mood, "energy": max(1, min(5, round(2.4 + 1.8 * trend + rng.uniform(-1, 1)))),
                  "nausea": max(0, min(3, round(1.6 - 1.4 * trend + rng.uniform(-.6, .6)))), "sleep": round(rng.uniform(5.8, 8.2), 1)}
        if offset % 7 == 0:
            weight += 0.42
            vitals["weight"] = round(weight, 1)
        entries.append({"day": day, "kind": "vitals", "item": "Daily check-in", "metrics": vitals, "demo": True})
    return entries


WHO_GIRL_WEIGHT = [3.2, 4.2, 5.1, 5.8, 6.4, 6.9, 7.3, 7.6, 7.9, 8.2, 8.5, 8.7, 8.9]
WHO_BOY_WEIGHT = [3.3, 4.5, 5.6, 6.4, 7.0, 7.5, 7.9, 8.3, 8.6, 8.9, 9.2, 9.4, 9.6]
WHO_GIRL_LENGTH = [49.1, 53.7, 57.1, 59.8, 62.1, 64.0, 65.7, 67.3, 68.7, 70.1, 71.5, 72.8, 74.0]
WHO_BOY_LENGTH = [49.9, 54.7, 58.4, 61.4, 63.9, 65.9, 67.6, 69.2, 70.6, 72.0, 73.3, 74.5, 75.7]


def infant(profile, today=None, seed=11):
    rng = random.Random(seed)
    today = today or date.today()
    birth = profile["birth_date"] if isinstance(profile["birth_date"], date) else date.fromisoformat(str(profile["birth_date"]))
    age = (today.year - birth.year) * 12 + today.month - birth.month - (today.day < birth.day)
    girl = profile.get("sex") != "boy"
    weights, lengths = (WHO_GIRL_WEIGHT, WHO_GIRL_LENGTH) if girl else (WHO_BOY_WEIGHT, WHO_BOY_LENGTH)
    entries = []
    # Growth: monthly measurements from birth, tracking ~40th centile
    for m in range(0, min(age, 12) + 1):
        day = min(today, birth + timedelta(days=round(30.4 * m)))
        if day > today:
            break
        entries.append({"day": day, "kind": "growth", "item": "Weight", "value": round(weights[m] * 0.97 + rng.uniform(-.08, .08), 2), "unit": "kg", "demo": True})
        entries.append({"day": day, "kind": "growth", "item": "Length", "value": round(lengths[m] * 0.995 + rng.uniform(-.3, .3), 1), "unit": "cm", "demo": True})
    # Food introductions since 6 months
    start = birth + timedelta(days=183)
    intro = [("Ragi", "Grains", "Smooth porridge", "Tolerated"), ("Moong dal", "Legumes", "Smooth purée", "Tolerated"),
             ("Banana", "Fruit", "Mashed", "Tolerated"), ("Carrot", "Vegetables", "Steamed purée", "Tolerated"),
             ("Rice", "Grains", "Soft khichdi", "Tolerated"), ("Curd", "Dairy", "Plain", "Tolerated"),
             ("Egg", "Eggs", "Hard-boiled, mashed", "Tolerated"), ("Spinach", "Vegetables", "Mashed with dal", "Tolerated"),
             ("Peanut", "Nuts or seeds", "Thinned smooth butter", "Tolerated"), ("Pear", "Fruit", "Stewed purée", "Tolerated"),
             ("Sweet potato", "Vegetables", "Mashed", "Tolerated"), ("Wheat", "Grains", "Dalia porridge", "Uncertain"),
             ("Paneer", "Dairy", "Crumbled", "Tolerated"), ("Sesame", "Nuts or seeds", "Tahini in pumpkin", "Tolerated"),
             ("Masoor dal", "Legumes", "Mashed", "Tolerated"), ("Fish", "Meat or fish", "Flaked, steamed", "Tolerated")]
    diet = profile.get("diet") or "any"
    if diet in {"vegetarian", "vegan"}:
        intro = [i for i in intro if i[1] not in {"Meat or fish", "Eggs"} and (diet != "vegan" or i[1] != "Dairy")]
    if age >= 6:
        span = max(1, (today - start).days)
        count = min(len(intro), max(3, round(len(intro) * min(1, span / 120))))
        allergen_food = {"peanut": "Peanut", "egg": "Egg", "dairy": "Curd", "gluten": "Wheat", "fish": "Fish", "sesame": "Sesame"}
        tried = {food for food, *_ in intro[:count]}
        for i, (food, group, prep, outcome) in enumerate(intro[:count]):
            day = start + timedelta(days=round(i * span / count))
            note = "Mild redness around mouth after 1 h; cleared in 30 min. Retry advised after paediatrician review." if outcome == "Uncertain" else ""
            entries.append({"day": min(day, today), "kind": "introduction", "item": food, "group": group, "preparation": prep, "outcome": outcome, "note": note, "demo": True})
        # Daily feeds for the past 10 days
        for offset in range(9, -1, -1):
            day = today - timedelta(days=offset)
            options = [k for k, r in INFANT_RECIPES.items() if r["age"] <= max(age, 6) and all(allergen_food.get(a) in tried for a in r["allergens"]) and (diet == "any" or (diet == "vegetarian" and r["diet"] in {"veg", "vegan"}) or (diet == "vegan" and r["diet"] == "vegan"))]
            slots = ["Breakfast", "Lunch", "Snack", "Dinner"][: 2 + (age >= 8) + (age >= 9)]
            for slot in slots:
                if offset == 0 and slot in ("Snack", "Dinner"):
                    continue
                key = rng.choice(options)
                portion = rng.choice([0.75, 1, 1, 1.25])
                accepted = rng.random() < 0.72 + 0.02 * (9 - offset)
                meal = _meal(key, INFANT_RECIPES[key], slot, portion if accepted else 0.4, rng)
                meal["outcome"] = "Accepted" if accepted else "Declined"
                entries.append({"day": day, **meal})
    return entries


def reports(stage, today=None):
    today = today or date.today()
    if stage == "materna":
        return [
            {"report_date": today - timedelta(days=46), "kind": "Blood test (CBC)", "title": "Antenatal CBC · 1st visit",
             "details": {"hb": 10.4, "ferritin": 18, "platelets": 245}, "notes": "Mild anaemia. IFA 1 tab daily started."},
            {"report_date": today - timedelta(days=18), "kind": "Glucose / OGTT", "title": "OGTT 75 g (24–28 wk screen)",
             "details": {"fasting_glucose": 88, "ogtt_2h": 128}, "notes": "Within DIPSI limit (< 140 mg/dL at 2 h)."},
            {"report_date": today - timedelta(days=9), "kind": "Thyroid profile", "title": "TSH follow-up",
             "details": {"tsh": 2.1, "vitamin_d": 18}, "notes": "Vitamin D deficient: supplement advised."},
        ]
    return [{"report_date": today - timedelta(days=12), "kind": "Growth check", "title": "Well-baby visit",
             "details": {"hb": 11.2}, "notes": "Growing along own centile. Continue vitamin D drops."}]
