from datetime import date
import calendar
import re

from ..services.culinary import norm

FDA = "https://www.fda.gov/food/people-risk-foodborne-illness/food-safety-booklet-pregnant-women-their-unborn-babies-and-children-under-five"
CDC = "https://www.cdc.gov/infant-toddler-nutrition/foods-and-drinks/"
ALLERGY = "https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/food-allergies"
ALCOHOL = "https://www.cdc.gov/alcohol-pregnancy/about/index.html"

RULES = {
    "P01": ("materna", "BLOCK", FDA, "Unpasteurized foods, raw or undercooked animal foods and raw sprouts"),
    "P02": ("materna", "REVIEW", FDA, "Verify pasteurization, preparation or safe cooking of high-risk foods"),
    "P03": ("materna", "BLOCK", ALCOHOL, "Alcohol in ingredient list"),
    "I01": ("tinybites", "BLOCK", CDC + "when-what-and-how-to-introduce-solid-foods.html", "Complementary feeding age gate"),
    "I02": ("tinybites", "REVIEW", CDC + "when-what-and-how-to-introduce-solid-foods.html", "Readiness and complementary feeding must be recorded"),
    "I03": ("tinybites", "BLOCK", CDC + "foods-and-drinks-to-limit.html", "Honey before 12 months and other unsuitable ingredients"),
    "I04": ("tinybites", "BLOCK", CDC + "choking-hazards.html", "Explicit choking hazard"),
    "I05": ("tinybites", "REVIEW", CDC + "choking-hazards.html", "Verify texture, preparation and suitability before feeding"),
    "I06": ("tinybites", "BLOCK", ALLERGY, "Previously suspected reaction"),
    "A01": ("all", "BLOCK", ALLERGY, "Matches a recorded allergy"),
    "A02": ("all", "BLOCK", "", "Matches a profile restriction or aversion"),
    "A03": ("all", "REVIEW", "", "Missing information required for screening"),
    "A04": ("all", "BLOCK", "", "Exceeds the configured cooking time"),
    "A05": ("all", "REVIEW", ALLERGY, "Check packaged or composite ingredients and cross-contact"),
}

ALIASES = {
    "milk": ("milk", "dairy", "casein", "whey", "cheese", "paneer", "yogurt", "yoghurt", "butter", "cream", "ghee"),
    "eggs": ("egg", "eggs", "albumen", "mayonnaise"),
    "peanuts": ("peanut", "peanuts", "groundnut", "groundnuts", "arachis"),
    "tree nuts": ("almond", "cashew", "walnut", "pecan", "pistachio", "hazelnut", "macadamia", "brazil nut", "pine nut", "nut"),
    "wheat": ("wheat", "semolina", "spelt", "farro", "bulgur", "flour", "bread", "pasta"),
    "soy": ("soy", "soya", "tofu", "tempeh", "edamame", "miso"),
    "sesame": ("sesame", "tahini"),
    "fish": ("fish", "salmon", "tuna", "cod", "tilapia", "anchovy", "sardine", "trout", "mackerel", "haddock", "halibut"),
    "shellfish": ("shrimp", "prawn", "crab", "lobster", "crawfish", "clam", "oyster", "mussel", "scallop"),
}
ANIMAL = ("chicken", "poultry", "turkey", "duck", "beef", "pork", "lamb", "bacon", "ham", "gelatin", "lard", *ALIASES["fish"], *ALIASES["shellfish"])
ALCOHOLS = ("wine", "vodka", "beer", "rum", "brandy", "whisky", "whiskey", "gin", "sake", "liqueur", "tequila", "bourbon", "mirin")

def match(text, phrase):
    return bool(phrase and re.search(r"(?<!\w)" + re.escape(phrase) + r"(?:s|es)?(?!\w)", text))

def any_match(text, phrases):
    return any(match(text, phrase) for phrase in phrases)

def months_old(born, today=None):
    today = today or date.today()
    if isinstance(born, str):
        born = date.fromisoformat(born)
    months = (today.year - born.year) * 12 + today.month - born.month
    anniversary = min(born.day, calendar.monthrange(today.year, today.month)[1])
    return months - (today.day < anniversary)

def rulebook():
    return [{"id": key, "population": stage, "severity": level, "source": source,
             "restriction": condition, "condition": condition, "version": "1.0.0",
             "effectiveDate": "2026-11-14", "reviewDate": None}
            for key, (stage, level, source, condition) in RULES.items()]

def validate(recipe, profile, *, reactions=(), introduced=()):
    rules = {item["id"]: item for item in rulebook()}
    findings = []
    def add(key, note):
        findings.append({**rules[key], "message": note})
    stage = profile["stage"]
    ing = recipe["ingredients"]
    component = " | ".join(norm(f"{i['name']} {i.get('state','')} {i.get('alias','')}") for i in ing)
    preparation = " | ".join([norm(recipe["title"]), component, *map(norm, recipe["steps"])])
    if not recipe["ingredientsStructured"] or not recipe["steps"]:
        add("A03", "RecipeDB needs to provide structured ingredients and preparation steps.")
    if not recipe["servings"]:
        add("A03", "RecipeDB serving information is needed to plan portions.")
    for allergy in profile.get("allergies", []):
        aliases = next((terms for key, terms in ALIASES.items() if allergy == key or allergy in terms), (allergy,))
        if any_match(component, aliases):
            add("A01", f"Ingredient matches the recorded allergy: {allergy}.")
    for term in profile.get("restrictions", []) + profile.get("aversions", []):
        if match(component, term):
            add("A02", f"Ingredient matches an exclusion: {term}.")
    if (profile.get("allergies") or profile.get("restrictions")) and any_match(component, ("sauce", "stock", "seasoning", "mix", "prepared", "broth", "dressing", "flavoring")):
        add("A05", "A composite ingredient may conceal restricted ingredients.")
    diet = profile.get("diet", "any")
    if diet in {"vegan", "vegetarian"}:
        diet_terms = ANIMAL + ALIASES["eggs"] + ALIASES["milk"] + ("honey",) if diet == "vegan" else ANIMAL
        if any_match(component, diet_terms):
            add("A02", f"Ingredient conflicts with the {diet} preference.")
        tags = recipe.get("diet", [])
        if diet not in norm(tags) and "vegan" not in norm(tags):
            add("A03", "Diet classification is unavailable or does not confirm this diet.")
    if profile.get("minutes"):
        if recipe["minutes"] is None:
            add("A03", "Cooking time is missing.")
        elif recipe["minutes"] > profile["minutes"]:
            add("A04", "Recipe time exceeds the cooking limit.")
    if stage == "materna":
        if re.search(r"\b(unpasteuri[sz]ed|sashimi|ceviche|raw sprouts|raw milk|raw egg|raw oyster|undercooked|rare steak)\b", preparation):
            add("P01", "Recipe contains an explicitly high-risk food or preparation.")
        if any_match(component, ALCOHOLS):
            add("P03", "An ingredient may contain alcohol.")
        if any_match(component, ANIMAL + ALIASES["milk"] + ALIASES["eggs"] + ("sprouts", "deli meat")):
            add("P02", "Confirm safe temperatures and pasteurization where relevant before planning.")
    if stage == "tinybites":
        age = months_old(profile["birth_date"])
        if age < 6 or age >= 24:
            add("I01", "Complementary recipes are available for the configured 6–23 month program.")
        if not (profile.get("ready") and profile.get("complementary")):
            add("I02", "Record readiness and complementary feeding status.")
        if (age < 12 and match(component, "honey")) or any_match(component, ALCOHOLS + ("added sugar", "unpasteurized", "unpasteurised", "raw milk", "sugar", "syrup")):
            add("I03", "Recipe contains an ingredient restricted for this feeding stage.")
        if any_match(preparation, ("whole grape", "whole nut", "popcorn", "hard candy", "hot dog", "raw carrot", "raw apple", "whole peanut", "chunks of peanut butter")):
            add("I04", "The listed preparation includes a potential choking hazard.")
        for term in reactions:
            if match(component, norm(term)):
                add("I06", f"A suspected reaction is recorded for {term}.")
        known = {norm(i) for i in introduced}
        names = {norm(i["name"]) for i in ing if norm(i["name"]) != "water"}
        restricted = any_match(component, ANIMAL + ALIASES["milk"] + ALIASES["eggs"] + ("salt", "nuts", "peanuts"))
        smooth = bool(re.search(r"\b(puree|purée|blend until smooth|strain until smooth)\b", preparation))
        # Only a conservative subset of previously tolerated plant purées is eligible.
        plain = {"apple", "pear", "banana", "pumpkin", "carrot", "sweet potato", "peas", "avocado", "squash"}
        if not names or not names <= known or not names <= plain or restricted or not smooth:
            add("I05", "Only documented smooth preparations of previously tolerated foods qualify for automatic planning.")
    state = "BLOCK" if any(f["severity"] == "BLOCK" for f in findings) else "REVIEW" if findings else "PASS"
    return {"state": state, "findings": findings, "version": "1.0.0"}
