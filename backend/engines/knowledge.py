"""Curated nutrition knowledge used by the NourishVerse agents.

Values are per serving and approximate, compiled from Indian Food Composition Tables
(IFCT 2017, ICMR-NIN) style estimates for home portions. They are planning estimates,
not lab measurements. Every agent answer says so.
"""

SOURCES = {
    "icmr": ("ICMR-NIN Dietary Guidelines for Indians, 2024", "https://www.nin.res.in/dietaryguidelines/pdfjs/locale/DGI07052024P.pdf"),
    "icmr_rda": ("ICMR-NIN Nutrient Requirements for Indians, 2020", "https://www.nin.res.in/RDA_Full_Report_2024.pdf"),
    "who_anc": ("WHO antenatal care recommendations", "https://www.who.int/publications/i/item/9789241549912"),
    "who_cf": ("WHO guideline for complementary feeding of infants and young children 6–23 months (2023)", "https://www.who.int/publications/i/item/9789240081864"),
    "who_growth": ("WHO Child Growth Standards", "https://www.who.int/tools/child-growth-standards"),
    "acog_caffeine": ("ACOG: Moderate caffeine consumption during pregnancy", "https://www.acog.org/clinical/clinical-guidance/committee-opinion/articles/2010/08/moderate-caffeine-consumption-during-pregnancy"),
    "fda_food": ("FDA: Food safety for pregnant women", "https://www.fda.gov/food/people-risk-foodborne-illness/food-safety-pregnant-women-and-their-unborn-babies"),
    "fda_fish": ("FDA/EPA advice about eating fish", "https://www.fda.gov/food/consumers/advice-about-eating-fish"),
    "amb": ("Anaemia Mukt Bharat (MoHFW)", "https://anemiamuktbharat.info/"),
    "iom_weight": ("IOM/NAM: Weight gain during pregnancy (2009)", "https://www.ncbi.nlm.nih.gov/books/NBK32813/"),
    "cdc_bf": ("CDC: How much and how often to breastfeed", "https://www.cdc.gov/infant-toddler-nutrition/breastfeeding/how-much-and-how-often.html"),
    "cdc_choking": ("CDC: Choking hazards for infants and toddlers", "https://www.cdc.gov/infant-toddler-nutrition/foods-and-drinks/choking-hazards.html"),
    "cdc_avoid": ("CDC: Foods and drinks to avoid or limit for infants", "https://www.cdc.gov/infant-toddler-nutrition/foods-and-drinks/foods-and-drinks-to-limit.html"),
    "niaid_peanut": ("NIAID addendum guidelines for peanut allergy prevention", "https://www.niaid.nih.gov/diseases-conditions/guidelines-clinicians-and-patients-food-allergy"),
    "aap_vitd": ("AAP / HealthyChildren: Vitamin D & iron supplements for babies", "https://www.healthychildren.org/English/ages-stages/baby/feeding-nutrition/Pages/Vitamin-Iron-Supplements.aspx"),
    "iap": ("Indian Academy of Pediatrics: IYCF guidelines", "https://iapindia.org/"),
    "nhs_constipation": ("NHS: Constipation in pregnancy", "https://www.nhs.uk/pregnancy/related-conditions/common-symptoms/constipation/"),
    "nhs_heartburn": ("NHS: Indigestion and heartburn in pregnancy", "https://www.nhs.uk/pregnancy/related-conditions/common-symptoms/indigestion-and-heartburn/"),
    "nhs_fasting": ("NHS: Fasting and pregnancy guidance", "https://www.nhs.uk/pregnancy/keeping-well/"),
}

# ---------------------------------------------------------------------------
# Daily reference targets
# ---------------------------------------------------------------------------
NUTRIENTS = [
    # key, label, unit
    ("kcal", "Energy", "kcal"), ("protein", "Protein", "g"), ("iron", "Iron", "mg"),
    ("calcium", "Calcium", "mg"), ("folate", "Folate", "µg"), ("fiber", "Fibre", "g"),
    ("vitc", "Vitamin C", "mg"), ("omega3", "Omega-3", "g"), ("zinc", "Zinc", "mg"),
]


def maternal_targets(profile):
    """ICMR-NIN 2020 RDA style targets for a moderately active Indian woman (55 kg reference)."""
    phase = (profile or {}).get("mother_stage") or "pregnant"
    trimester = int((profile or {}).get("trimester") or 2)
    base = {"kcal": 2130, "protein": 46, "iron": 29, "calcium": 1000, "folate": 220, "fiber": 30, "vitc": 65,
            "omega3": 1.4, "zinc": 11, "water": 2.5}
    if phase == "pregnant":
        base.update(kcal=base["kcal"] + (0 if trimester == 1 else 350), protein=46 + (0.5 if trimester == 1 else 9.5 if trimester == 2 else 22),
                    iron=27, folate=570, calcium=1000, zinc=14.5, water=3.0, omega3=1.4)
    elif phase == "lactating":
        base.update(kcal=base["kcal"] + 600, protein=46 + 16.9, iron=23, folate=330, calcium=1200, zinc=14, water=3.5, omega3=1.3, vitc=115)
    return {k: round(v, 1) for k, v in base.items()}


def infant_targets(age_months):
    """Energy needed from complementary foods (WHO) and intake reference values for 6–23 months."""
    age = age_months or 0
    if age < 6:
        return {"kcal": 0, "protein": 9.1, "iron": 0.27, "calcium": 200, "zinc": 2, "fiber": 0, "vitc": 40, "feeds": 8}
    if age < 9:
        return {"kcal": 200, "protein": 11, "iron": 11, "calcium": 260, "zinc": 3, "fiber": 5, "vitc": 50, "feeds": 3}
    if age < 12:
        return {"kcal": 300, "protein": 11, "iron": 11, "calcium": 260, "zinc": 3, "fiber": 5, "vitc": 50, "feeds": 4}
    return {"kcal": 550, "protein": 13, "iron": 7, "calcium": 700, "zinc": 3, "fiber": 14, "vitc": 15, "feeds": 5}


# ---------------------------------------------------------------------------
# Recipe bank (maternal)
# diet: veg | egg | fish | vegan ; allergens use the same words a profile would record
# ---------------------------------------------------------------------------
MATERNAL_RECIPES = {
    "ragi-date-porridge": dict(
        name="Ragi & Date Porridge with Cardamom", meal="Breakfast", minutes=12, cost=28, diet="veg",
        kcal=290, protein=8, carbs=52, fat=6, fiber=6, iron=3.9, calcium=380, folate=40, vitc=2, omega3=0.1, zinc=1.6,
        tags=["calcium", "iron", "sweet", "comfort", "warm", "quick", "breakfast", "mood"], allergens=["dairy"],
        ingredients=["Ragi (finger millet) flour – 40 g", "Milk or fortified soy milk – 200 ml", "Dates – 2, chopped", "Cardamom – a pinch", "Walnuts – 1 tbsp (optional)"],
        steps=["Whisk ragi into ½ cup cold water so it doesn't lump.", "Simmer with milk 6–8 minutes, stirring, until glossy.", "Stir in dates and cardamom; top with walnuts."],
        why="Ragi is one of the richest plant sources of calcium (≈344 mg/100 g) and the warm, sweet profile settles a low mood without refined sugar.",
        swap="Gestational diabetes: use 1 date + ½ stewed apple and add 1 tbsp chia for slower glucose release."),
    "palak-moong-chilla": dict(
        name="Palak Moong Dal Chilla with Mint Curd", meal="Breakfast", minutes=20, cost=32, diet="veg",
        kcal=320, protein=18, carbs=38, fat=9, fiber=8, iron=4.6, calcium=210, folate=210, vitc=25, omega3=0.1, zinc=2.1,
        tags=["protein", "folate", "iron", "savory", "crispy", "quick", "budget", "breakfast"], allergens=["dairy"],
        ingredients=["Soaked yellow moong dal – ½ cup", "Spinach – 1 cup, blanched", "Ginger & green chilli – to taste", "Ajwain – ¼ tsp", "Thick curd with mint – ½ cup"],
        steps=["Grind soaked moong with spinach, ginger and chilli into a pourable batter.", "Spread thin on a hot tawa with ½ tsp oil; cook 2 min per side.", "Serve with mint curd."],
        why="Moong + spinach gives 18 g protein and ~37% of the pregnancy folate target in one plate, and it cooks in 20 minutes.",
        swap="Vegan: serve with peanut-free coconut chutney instead of curd."),
    "rajma-brown-rice": dict(
        name="Rajma Brown-Rice Bowl with Lemon Kachumber", meal="Lunch", minutes=35, cost=38, diet="vegan",
        kcal=480, protein=19, carbs=78, fat=9, fiber=15, iron=5.8, calcium=140, folate=250, vitc=30, omega3=0.2, zinc=2.8,
        tags=["iron", "fiber", "folate", "protein", "budget", "savory", "meal-prep", "lunch"], allergens=[],
        ingredients=["Rajma – ½ cup, soaked overnight", "Brown rice – ½ cup cooked", "Onion-tomato masala", "Cucumber, tomato, onion kachumber with lemon"],
        steps=["Pressure-cook soaked rajma 4–5 whistles until fully soft (never undercook kidney beans).", "Simmer in onion-tomato masala 10 minutes.", "Serve over brown rice with lemony kachumber for vitamin C."],
        why="Kidney beans bring non-heme iron; the lemon kachumber's vitamin C roughly doubles how much of it you absorb.",
        swap="Short on time: use a pressure cooker batch on Sunday; it keeps 3 days refrigerated."),
    "masoor-khichdi": dict(
        name="Masoor Dal Khichdi with Ghee & Carrot", meal="Dinner", minutes=25, cost=26, diet="veg",
        kcal=380, protein=15, carbs=62, fat=8, fiber=9, iron=3.8, calcium=70, folate=150, vitc=6, omega3=0.1, zinc=2.0,
        tags=["comfort", "bland", "nausea", "gentle", "warm", "budget", "dinner", "mood", "heartburn"], allergens=["dairy"],
        ingredients=["Rice – ⅓ cup", "Masoor dal – ⅓ cup", "Carrot – 1, diced", "Turmeric & jeera", "Ghee – 1 tsp"],
        steps=["Rinse rice and dal; pressure-cook with carrot, turmeric and 3 cups water for 3 whistles.", "Temper jeera in ghee and pour over.", "Eat warm, in small portions."],
        why="Soft, low-fat and lightly spiced: easy to keep down, and lentils still deliver 15 g protein.",
        swap="Vegan: replace ghee with cold-pressed groundnut or mustard oil (unless allergic)."),
    "lemon-ginger-poha": dict(
        name="Lemon-Ginger Poha with Peas", meal="Breakfast", minutes=15, cost=18, diet="vegan",
        kcal=310, protein=8, carbs=52, fat=8, fiber=5, iron=4.2, calcium=40, folate=60, vitc=18, omega3=0.1, zinc=1.1,
        tags=["nausea", "quick", "light", "sour", "budget", "breakfast", "iron"], allergens=["peanut"],
        ingredients=["Thick poha – 1 cup, rinsed", "Green peas – ¼ cup", "Grated ginger – 1 tsp", "Lemon juice – 1 tbsp", "Roasted peanuts – 1 tbsp (optional)"],
        steps=["Rinse poha and let it soften 2 minutes.", "Sauté mustard seeds, curry leaves, ginger and peas; add poha and turmeric.", "Finish with lemon. Eat slowly, at room temperature."],
        why="Ginger has the best evidence of any food for pregnancy nausea, lemon's sourness helps many women, and flattened rice is a classic iron source.",
        swap="Peanut allergy: use roasted chana dal for crunch."),
    "steamed-sprout-chaat": dict(
        name="Steamed Sprouted Moong & Pomegranate Chaat", meal="Snack", minutes=12, cost=22, diet="vegan",
        kcal=210, protein=12, carbs=34, fat=3, fiber=8, iron=2.6, calcium=50, folate=180, vitc=22, omega3=0.1, zinc=1.4,
        tags=["folate", "sour", "tangy", "craving", "protein", "budget", "snack", "fresh"], allergens=[],
        ingredients=["Sprouted moong – 1 cup, steamed 5 min", "Pomegranate – ¼ cup", "Onion, tomato, coriander", "Chaat masala & lemon"],
        steps=["Steam sprouts 5 minutes (raw sprouts are a listeria and salmonella risk in pregnancy).", "Toss with pomegranate, vegetables, lemon and chaat masala."],
        why="Hits a tangy craving while adding folate and plant protein; steaming keeps it pregnancy-safe.",
        swap="Low on time: buy ready sprouts but always steam them."),
    "egg-bhurji-wrap": dict(
        name="Egg Bhurji Multigrain Wrap", meal="Breakfast", minutes=15, cost=30, diet="egg",
        kcal=360, protein=20, carbs=32, fat=16, fiber=6, iron=2.9, calcium=120, folate=90, vitc=12, omega3=0.2, zinc=2.2,
        tags=["protein", "quick", "savory", "choline", "breakfast", "budget"], allergens=["egg", "gluten"],
        ingredients=["Eggs – 2, cooked until firm", "Multigrain roti – 1", "Onion, capsicum, tomato", "Coriander"],
        steps=["Scramble eggs with vegetables until no runny parts remain.", "Roll into a warm roti."],
        why="Two eggs give ~12 g complete protein and choline for the baby's brain development; fully cooked eggs avoid salmonella risk.",
        swap="Gluten-free: use a jowar roti."),
    "tofu-millet-pulao": dict(
        name="Tofu & Vegetable Foxtail-Millet Pulao", meal="Dinner", minutes=30, cost=45, diet="vegan",
        kcal=420, protein=20, carbs=55, fat=12, fiber=9, iron=4.0, calcium=350, folate=90, vitc=30, omega3=0.6, zinc=2.4,
        tags=["calcium", "protein", "mood", "magnesium", "dinner", "savory", "low-gi"], allergens=["soy"],
        ingredients=["Foxtail millet – ½ cup", "Firm tofu (calcium-set) – 100 g", "Beans, carrot, peas", "Whole spices, mint"],
        steps=["Rinse and soak millet 20 minutes.", "Sauté whole spices, vegetables and cubed tofu.", "Add millet and 1¼ cups water; cook covered 15 minutes."],
        why="Calcium-set tofu and millet give a vegan calcium boost; magnesium-rich millet supports sleep and mood.",
        swap="Soy allergy: use paneer (if dairy is fine) or chickpeas."),
    "methi-thepla": dict(
        name="Methi Thepla with Curd", meal="Lunch", minutes=25, cost=24, diet="veg",
        kcal=340, protein=11, carbs=46, fat=12, fiber=7, iron=3.4, calcium=220, folate=120, vitc=8, omega3=0.1, zinc=1.5,
        tags=["iron", "folate", "lactation", "travel", "savory", "lunch", "budget"], allergens=["gluten", "dairy"],
        ingredients=["Whole-wheat flour – ¾ cup", "Fresh methi leaves – 1 cup", "Curd, turmeric, ajwain", "Sesame seeds – 1 tsp"],
        steps=["Knead flour with methi, curd and spices.", "Roll thin and roast on a tawa with minimal oil.", "Serve with curd."],
        why="Fenugreek leaves add iron and folate; theplas travel well for busy days and are a traditional lactation food.",
        swap="Gluten-free: make with jowar + besan."),
    "baked-fish-quinoa": dict(
        name="Baked Rohu Tikka with Quinoa & Greens", meal="Dinner", minutes=30, cost=85, diet="fish",
        kcal=420, protein=34, carbs=35, fat=13, fiber=5, iron=2.5, calcium=90, folate=70, vitc=15, omega3=0.9, zinc=2.0,
        tags=["omega3", "dha", "protein", "mood", "dinner", "savory"], allergens=["fish"],
        ingredients=["Rohu or salmon fillet – 120 g", "Curd-ginger-garlic marinade", "Quinoa – ½ cup cooked", "Sautéed greens"],
        steps=["Marinate fish 15 minutes.", "Bake at 200 °C for 15 minutes until it flakes and reaches 63 °C inside.", "Serve with quinoa and greens."],
        why="Low-mercury fish 2–3 times a week supplies DHA for the baby's brain and eyes and is linked to better maternal mood.",
        swap="Vegetarian: walnuts + ground flaxseed provide ALA omega-3 (not DHA; ask about an algal DHA supplement)."),
    "amla-beet-smoothie": dict(
        name="Amla-Beetroot-Carrot Smoothie with Chia", meal="Snack", minutes=8, cost=25, diet="vegan",
        kcal=180, protein=5, carbs=30, fat=5, fiber=7, iron=1.9, calcium=140, folate=60, vitc=120, omega3=1.8, zinc=0.8,
        tags=["vitc", "iron-absorption", "omega3", "fresh", "quick", "snack", "sour"], allergens=[],
        ingredients=["Amla – 1 (or ½ tsp amla powder)", "Beetroot – ½, steamed", "Carrot – 1", "Chia seeds – 1 tbsp, soaked", "Water or coconut water"],
        steps=["Blend everything until smooth.", "Drink alongside an iron-rich meal, not with tea."],
        why="Amla is exceptionally rich in vitamin C, which converts plant iron into its absorbable form.",
        swap="Gestational diabetes: skip coconut water; keep beetroot to ¼."),
    "paneer-bajra-roti": dict(
        name="Paneer Bhurji with Bajra Roti", meal="Lunch", minutes=25, cost=55, diet="veg",
        kcal=430, protein=22, carbs=42, fat=19, fiber=8, iron=4.8, calcium=420, folate=70, vitc=10, omega3=0.1, zinc=2.6,
        tags=["calcium", "protein", "lactation", "savory", "lunch", "satiating"], allergens=["dairy"],
        ingredients=["Paneer – 80 g, crumbled", "Bajra (pearl millet) flour – ½ cup", "Onion, tomato, capsicum", "Jeera, turmeric"],
        steps=["Knead bajra with warm water and pat into rotis; roast on tawa.", "Sauté vegetables, add paneer and spices for 3 minutes.", "Serve together."],
        why="Bajra is an iron-rich millet; paneer adds calcium and protein, both of which rise sharply while breastfeeding.",
        swap="Vegan: tofu bhurji works the same way."),
    "lauki-chana-jowar": dict(
        name="Lauki Chana Dal with Jowar Roti", meal="Dinner", minutes=30, cost=30, diet="vegan",
        kcal=360, protein=16, carbs=50, fat=8, fiber=12, iron=3.6, calcium=90, folate=140, vitc=12, omega3=0.1, zinc=2.0,
        tags=["low-gi", "gdm", "fiber", "protein", "dinner", "light", "heartburn"], allergens=[],
        ingredients=["Chana dal – ⅓ cup", "Lauki (bottle gourd) – 1 cup cubed", "Jowar flour – ½ cup", "Tomato, turmeric, jeera"],
        steps=["Pressure-cook chana dal with lauki and turmeric.", "Temper with jeera and tomato.", "Serve with fresh jowar rotis."],
        why="Chana dal has one of the lowest glycaemic indices of Indian pulses; with high-fibre jowar it keeps post-meal glucose steady.",
        swap="Add a side of curd if dairy is fine, to slow glucose rise further."),
    "makhana-trail": dict(
        name="Roasted Makhana, Seed & Cinnamon Mix", meal="Snack", minutes=10, cost=35, diet="vegan",
        kcal=190, protein=6, carbs=18, fat=11, fiber=3, iron=1.1, calcium=80, folate=10, vitc=0, omega3=0.6, zinc=1.0,
        tags=["crunchy", "snack", "low-gi", "gdm", "mood", "sweet", "magnesium"], allergens=["tree nut"],
        ingredients=["Makhana (fox nuts) – 1 cup", "Pumpkin & sunflower seeds – 1 tbsp each", "Almonds – 6", "Cinnamon – ½ tsp"],
        steps=["Dry-roast makhana 5–6 minutes until crisp.", "Toss with seeds, almonds and cinnamon while warm."],
        why="A crunchy, sweet-tasting snack without sugar: cinnamon gives sweetness, seeds add magnesium for mood and sleep.",
        swap="Tree-nut allergy: drop the almonds and double the seeds."),
    "coconut-upma": dict(
        name="Vegetable Rava Upma with Curry Leaves", meal="Breakfast", minutes=15, cost=20, diet="vegan",
        kcal=300, protein=7, carbs=45, fat=10, fiber=6, iron=2.1, calcium=50, folate=60, vitc=15, omega3=0.1, zinc=0.9,
        tags=["quick", "savory", "light", "nausea", "breakfast", "budget"], allergens=["gluten"],
        ingredients=["Roasted rava – ½ cup", "Carrot, beans, peas", "Curry leaves, mustard seeds", "Grated coconut – 1 tbsp"],
        steps=["Temper mustard and curry leaves; sauté vegetables.", "Add 1¼ cups hot water, then rava in a stream while stirring.", "Cover 3 minutes; top with coconut."],
        why="Soft, warm and savoury: a good option for queasy mornings.", swap="Gluten-free: use broken foxtail millet."),
    "methi-flax-laddoo": dict(
        name="Oats, Flaxseed & Methi-Seed Laddoo", meal="Snack", minutes=20, cost=18, diet="vegan",
        kcal=210, protein=6, carbs=24, fat=10, fiber=4, iron=2.3, calcium=60, folate=30, vitc=1, omega3=1.2, zinc=1.0,
        tags=["lactation", "energy", "snack", "sweet", "omega3", "meal-prep"], allergens=[],
        ingredients=["Rolled oats – ½ cup, roasted", "Ground flaxseed – 2 tbsp", "Soaked methi seeds – 1 tsp, ground", "Dates – 4, blended", "Sesame seeds – 1 tbsp"],
        steps=["Dry-roast oats and sesame.", "Blend with dates, flax and methi into a dough.", "Shape into 8 laddoos; keep 5 days."],
        why="Calorie- and omega-3-dense snack for the extra ~600 kcal a breastfeeding mother needs; methi is a traditional galactagogue.",
        swap="Sesame allergy: use pumpkin seeds."),
    "jeera-dalia": dict(
        name="Jeera Vegetable Dalia (Broken Wheat)", meal="Dinner", minutes=25, cost=22, diet="vegan",
        kcal=330, protein=11, carbs=55, fat=7, fiber=10, iron=3.0, calcium=50, folate=70, vitc=12, omega3=0.1, zinc=1.6,
        tags=["fiber", "constipation", "light", "postpartum", "heartburn", "dinner", "gentle"], allergens=["gluten"],
        ingredients=["Broken wheat – ⅓ cup", "Moong dal – 2 tbsp", "Bottle gourd, carrot, peas", "Jeera, ginger"],
        steps=["Roast dalia lightly.", "Pressure-cook with dal, vegetables and 3 cups water for 3 whistles.", "Temper with jeera."],
        why="High-fibre and soft. Eat dinner 2–3 hours before lying down to reduce reflux.", swap="Gluten-free: use foxtail millet."),
    "chana-palak": dict(
        name="Chana Palak with Millet Roti", meal="Dinner", minutes=30, cost=34, diet="vegan",
        kcal=440, protein=18, carbs=62, fat=12, fiber=14, iron=6.1, calcium=180, folate=280, vitc=20, omega3=0.2, zinc=2.6,
        tags=["iron", "folate", "fiber", "protein", "dinner", "savory", "anaemia", "budget"], allergens=[],
        ingredients=["Boiled chickpeas – ¾ cup", "Spinach – 2 cups, puréed", "Onion, tomato, garlic", "Bajra or jowar roti – 1", "Lemon wedge"],
        steps=["Sauté onion, garlic and tomato; add spinach purée.", "Add chickpeas, simmer 10 minutes.", "Squeeze lemon on top at the table."],
        why="The most iron-dense dinner in the bank: about 22% of the pregnancy iron target, with lemon for absorption.",
        swap="Eat it 2 hours apart from tea, coffee or a calcium tablet so they don't block the iron."),
    "jeera-buttermilk": dict(
        name="Cucumber-Mint Chaas with Roasted Jeera", meal="Snack", minutes=5, cost=12, diet="veg",
        kcal=70, protein=3, carbs=8, fat=2, fiber=1, iron=0.3, calcium=140, folate=15, vitc=4, omega3=0, zinc=0.4,
        tags=["heartburn", "hydration", "cooling", "nausea", "snack", "probiotic"], allergens=["dairy"],
        ingredients=["Curd – ½ cup", "Cold water – 1 cup", "Cucumber – ¼, grated", "Mint, roasted jeera, pinch of salt"],
        steps=["Blend curd and water; stir in cucumber, mint and jeera.", "Sip slowly, upright."],
        why="Cooling, hydrating and probiotic. Many women find chaas eases burning more than plain water does.", swap="Vegan: coconut-yoghurt chaas."),
    "hung-curd-berries": dict(
        name="Hung Curd with Berries, Chia & Cinnamon", meal="Snack", minutes=5, cost=40, diet="veg",
        kcal=190, protein=12, carbs=16, fat=8, fiber=6, iron=0.8, calcium=250, folate=30, vitc=25, omega3=1.8, zinc=1.0,
        tags=["sweet", "craving", "gdm", "low-gi", "calcium", "protein", "snack", "creamy"], allergens=["dairy"],
        ingredients=["Hung curd – ¾ cup", "Strawberries or jamun – ½ cup", "Chia seeds – 1 tbsp", "Cinnamon"],
        steps=["Layer curd, berries and soaked chia.", "Dust with cinnamon instead of sugar."],
        why="Creamy and sweet without a glucose spike: protein, fat and fibre blunt the rise, and jamun is a traditional low-GI fruit.",
        swap="Vegan: thick soy yoghurt."),
}

INFANT_RECIPES = {
    "ragi-banana-mash": dict(
        name="Ragi Banana Porridge", age=6, texture="Smooth purée", minutes=10, diet="veg",
        kcal=95, protein=2.0, iron=1.2, zinc=0.4, calcium=60, fiber=2, vitc=3, tags=["iron", "calcium", "first-foods", "sweet", "energy"], allergens=[],
        ingredients=["Sprouted ragi flour – 1 tbsp", "Water or expressed breast milk – ½ cup", "Ripe banana – ¼, mashed"],
        steps=["Whisk ragi into water with no lumps.", "Cook 5–6 minutes, stirring, until thick.", "Cool and stir in mashed banana. No sugar or salt."],
        why="Sprouted ragi is an iron- and calcium-rich traditional first food; banana gives natural sweetness.", portion="2–3 tbsp, building to ½ cup"),
    "moong-dal-puree": dict(
        name="Moong Dal Purée with Ghee", age=6, texture="Smooth purée", minutes=20, diet="veg",
        kcal=70, protein=4.5, iron=0.9, zinc=0.5, calcium=20, fiber=1.5, vitc=1, tags=["protein", "first-foods", "gentle", "savory"], allergens=["dairy"],
        ingredients=["Split yellow moong – 2 tbsp", "Water – 1 cup", "Pinch of turmeric", "Ghee – ¼ tsp"],
        steps=["Pressure-cook moong 4 whistles until very soft.", "Blend smooth; thin with cooking water.", "Stir in ghee."],
        why="Gentle protein that most babies digest easily; thicken it gradually as the baby learns to swallow.", portion="2–4 tbsp"),
    "spinach-lentil-mash": dict(
        name="Spinach, Potato & Masoor Mash", age=7, texture="Thick mash", minutes=20, diet="veg",
        kcal=90, protein=4.0, iron=1.6, zinc=0.6, calcium=35, fiber=2.5, vitc=8, tags=["iron", "zinc", "savory", "vegetable"], allergens=[],
        ingredients=["Masoor dal – 1 tbsp", "Potato – ¼ small", "Spinach – 4 leaves", "Tomato – a few pieces (vitamin C)"],
        steps=["Cook dal, potato and tomato until soft.", "Add spinach for the last 2 minutes.", "Mash to the texture your baby manages."],
        why="Lentils plus greens are among the best vegetarian iron sources; tomato's vitamin C helps absorption.", portion="3–5 tbsp"),
    "egg-sweet-potato": dict(
        name="Egg & Sweet Potato Mash", age=7, texture="Thick mash", minutes=15, diet="egg",
        kcal=110, protein=4.0, iron=0.9, zinc=0.6, calcium=30, fiber=1.5, vitc=4, tags=["allergen", "egg", "protein", "choline"], allergens=["egg"],
        ingredients=["Egg – 1, hard-boiled", "Sweet potato – ¼, steamed", "Breast milk or formula to loosen"],
        steps=["Hard-boil the egg 10 minutes (fully cooked).", "Mash a quarter of the egg with sweet potato.", "Increase to a whole egg over the week if tolerated."],
        why="Introducing well-cooked egg early, around 6 months, lowers the chance of egg allergy.", portion="1–2 tbsp at first"),
    "soft-khichdi": dict(
        name="Soft Vegetable Khichdi with Ghee", age=7, texture="Thick mash", minutes=25, diet="veg",
        kcal=120, protein=4.0, iron=1.0, zinc=0.7, calcium=25, fiber=2, vitc=5, tags=["energy", "comfort", "savory", "staple", "weight"], allergens=["dairy"],
        ingredients=["Rice – 1 tbsp", "Moong dal – 1 tbsp", "Carrot or pumpkin – 2 tbsp", "Ghee – ½ tsp"],
        steps=["Pressure-cook everything with 1 cup water for 4 whistles.", "Mash well; add ghee.", "Keep it thick enough to stay on a tilted spoon."],
        why="The classic Indian weaning meal: complete protein from rice + dal, and ghee for energy.", portion="¼–½ cup"),
    "peanut-ragi": dict(
        name="Peanut Butter Thinned into Ragi Porridge", age=6, texture="Smooth purée", minutes=10, diet="veg",
        kcal=130, protein=4.5, iron=1.3, zinc=0.6, calcium=70, fiber=2, vitc=0, tags=["allergen", "peanut", "energy", "weight"], allergens=["peanut"],
        ingredients=["Smooth, unsalted peanut butter – ½ tsp", "Ragi porridge – 3 tbsp (warm)"],
        steps=["Stir peanut butter into warm porridge until fully dissolved.", "Offer in the morning so you can watch for 2 hours.", "Never give whole or chopped peanuts."],
        why="Early, regular peanut (about 2 g peanut protein, 3 times a week) reduces peanut allergy risk (LEAP trial).", portion="½ tsp → 2 tsp over a week"),
    "paneer-pea-mash": dict(
        name="Paneer & Green Pea Mash", age=8, texture="Mashed with soft lumps", minutes=10, diet="veg",
        kcal=115, protein=6.0, iron=0.6, zinc=0.8, calcium=120, fiber=2, vitc=6, tags=["protein", "calcium", "quick", "dairy"], allergens=["dairy"],
        ingredients=["Fresh paneer – 2 tbsp, crumbled", "Green peas – 2 tbsp, boiled soft", "Pinch of jeera powder"],
        steps=["Mash peas well and slip off tough skins.", "Mix in crumbled paneer and jeera.", "Warm briefly."],
        why="A 10-minute protein and calcium boost; soft lumps build chewing skills.", portion="3–4 tbsp"),
    "carrot-beet-sticks": dict(
        name="Steamed Carrot & Beetroot Finger Sticks", age=9, texture="Soft finger food", minutes=12, diet="vegan",
        kcal=40, protein=1.0, iron=0.5, zinc=0.2, calcium=25, fiber=2, vitc=4, tags=["finger-food", "blw", "teething", "vegetable"], allergens=[],
        ingredients=["Carrot – ½", "Beetroot – ¼"],
        steps=["Cut into finger-length sticks about 1 cm thick.", "Steam 10–12 minutes until they squash between your fingers.", "Serve slightly cool. Never raw carrot (choking risk)."],
        why="Squishable sticks let a spoon-refusing baby self-feed and practise the palmar grasp.", portion="4–6 sticks"),
    "mini-idli": dict(
        name="Mini Idli with Thin Sambar", age=9, texture="Soft finger food", minutes=20, diet="vegan",
        kcal=110, protein=4.0, iron=0.8, zinc=0.6, calcium=30, fiber=2, vitc=5, tags=["finger-food", "blw", "fermented", "savory", "staple"], allergens=[],
        ingredients=["Idli batter – ½ cup", "Thin, mild sambar (no added salt) – 2 tbsp"],
        steps=["Steam mini idlis 10 minutes.", "Cool, quarter, and dip in mild sambar.", "Let the baby pick them up."],
        why="Fermented batter is easy to digest and the soft, spongy texture is ideal for early self-feeding.", portion="3–4 mini idlis"),
    "dalia-apple": dict(
        name="Dalia & Stewed Apple Porridge", age=7, texture="Thick mash", minutes=20, diet="veg",
        kcal=100, protein=3.0, iron=0.8, zinc=0.5, calcium=20, fiber=2.5, vitc=3, tags=["fiber", "constipation", "wheat", "allergen", "sweet"], allergens=["gluten"],
        ingredients=["Fine broken wheat – 1 tbsp", "Apple – ¼, peeled and stewed", "Water – ¾ cup"],
        steps=["Cook dalia until very soft (about 15 minutes).", "Blend or mash with the stewed apple."],
        why="Introduces wheat and adds fibre for smoother stools.", portion="3–5 tbsp"),
    "fish-rice-mash": dict(
        name="Flaked Fish, Rice & Ghee Mash", age=8, texture="Mashed with soft lumps", minutes=20, diet="fish",
        kcal=125, protein=8.0, iron=0.5, zinc=0.5, calcium=20, fiber=0.5, vitc=1, tags=["allergen", "fish", "protein", "omega3", "weight"], allergens=["fish"],
        ingredients=["Boneless rohu or basa – 30 g", "Soft rice – 2 tbsp", "Ghee – ½ tsp"],
        steps=["Steam fish until it flakes; check carefully for bones.", "Mash with rice and ghee."],
        why="Low-mercury fish adds DHA and high-quality protein, and introduces the fish allergen.", portion="2–4 tbsp"),
    "tahini-pumpkin": dict(
        name="Tahini-Swirled Pumpkin Mash", age=7, texture="Thick mash", minutes=15, diet="vegan",
        kcal=95, protein=2.5, iron=1.1, zinc=0.5, calcium=70, fiber=2, vitc=6, tags=["allergen", "sesame", "calcium", "sweet"], allergens=["sesame"],
        ingredients=["Pumpkin – ½ cup, steamed", "Tahini (sesame paste) – ¼ tsp"],
        steps=["Mash pumpkin smooth.", "Swirl in tahini until fully mixed."],
        why="Introduces sesame, a common allergen in Indian kitchens, in a safe smooth form.", portion="3–4 tbsp"),
    "chickpea-avocado": dict(
        name="Chickpea & Avocado Smash on Toast Fingers", age=10, texture="Soft finger food", minutes=8, diet="vegan",
        kcal=140, protein=4.5, iron=1.2, zinc=0.7, calcium=30, fiber=3.5, vitc=4, tags=["quick", "finger-food", "energy", "weight", "iron"], allergens=["gluten"],
        ingredients=["Boiled chickpeas – 2 tbsp, skins removed", "Ripe avocado – ¼", "Lightly toasted bread – 1 slice, cut into fingers"],
        steps=["Mash chickpeas and avocado together.", "Spread thinly on toast fingers."],
        why="Calorie-dense healthy fats plus plant iron, ready in under 10 minutes.", portion="2–3 fingers"),
    "ragi-oat-pancake": dict(
        name="Ragi-Oat Mini Pancakes (no sugar)", age=10, texture="Soft finger food", minutes=15, diet="veg",
        kcal=120, protein=4.0, iron=1.4, zinc=0.6, calcium=90, fiber=2, vitc=2, tags=["finger-food", "blw", "iron", "calcium", "breakfast"], allergens=["dairy", "gluten"],
        ingredients=["Ragi flour – 1 tbsp", "Oats – 1 tbsp, powdered", "Mashed banana – 2 tbsp", "Milk – 2 tbsp"],
        steps=["Mix into a thick batter.", "Cook small rounds on a non-stick pan, 2 minutes per side.", "Cool and cut into strips."],
        why="Iron- and calcium-rich finger food that's easy to hold.", portion="2–3 mini pancakes"),
    "curd-rice-cucumber": dict(
        name="Chilled Curd Rice with Grated Cucumber", age=8, texture="Mashed with soft lumps", minutes=8, diet="veg",
        kcal=95, protein=3.0, iron=0.2, zinc=0.4, calcium=80, fiber=0.5, vitc=2, tags=["teething", "cooling", "probiotic", "calcium"], allergens=["dairy"],
        ingredients=["Soft rice – 2 tbsp, mashed", "Fresh curd – 2 tbsp", "Cucumber – 1 tbsp, finely grated"],
        steps=["Mix mashed rice with curd and cucumber.", "Chill 15 minutes and serve cool, not icy."],
        why="Cool and soothing on sore gums, with calcium and probiotics.", portion="¼ cup"),
    "rajma-rice-mash": dict(
        name="Mashed Rajma & Rice", age=9, texture="Mashed with soft lumps", minutes=40, diet="vegan",
        kcal=115, protein=5.0, iron=1.6, zinc=0.7, calcium=30, fiber=3, vitc=3, tags=["iron", "zinc", "savory", "staple"], allergens=[],
        ingredients=["Well-cooked rajma – 2 tbsp", "Soft rice – 2 tbsp", "Mild tomato gravy, no added salt"],
        steps=["Cook rajma very soft; mash and press out the skins.", "Mix with rice and a little gravy."],
        why="Iron and zinc from beans, a family meal adapted for baby.", portion="¼ cup"),
    "pear-prune-puree": dict(
        name="Pear & Prune Purée", age=6, texture="Smooth purée", minutes=12, diet="vegan",
        kcal=60, protein=0.5, iron=0.4, zinc=0.1, calcium=10, fiber=3, vitc=3, tags=["constipation", "fiber", "sweet", "fruit"], allergens=[],
        ingredients=["Ripe pear – ½, peeled", "Prunes (dried plum) – 2, soaked", "Water"],
        steps=["Simmer pear and prunes 8 minutes.", "Blend smooth."],
        why="Pears and prunes contain sorbitol and fibre, which soften stools naturally.", portion="2–3 tbsp, once a day"),
    "mango-curd-mash": dict(
        name="Chilled Mango-Curd Mash", age=7, texture="Smooth purée", minutes=5, diet="veg",
        kcal=70, protein=2.0, iron=0.2, zinc=0.3, calcium=60, fiber=1, vitc=18, tags=["teething", "cooling", "sweet", "vitc"], allergens=["dairy"],
        ingredients=["Ripe mango pulp – 2 tbsp", "Fresh curd – 2 tbsp"],
        steps=["Mix and chill 20 minutes.", "Serve cool from a spoon."],
        why="Cold, smooth and vitamin-C rich for fussy teething days.", portion="3–4 tbsp"),
}
