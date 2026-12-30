"""NourishVerse agents: Recipe Optimizer and Helper Analysis.

The agents read the user's plain-language prompt, the saved profile and medical reports,
then plan, screen and rank options. Seven scenarios per agent and stage are curated and
reviewed for demos; free-text prompts are routed to the closest scenario or composed
from the same knowledge base. Every answer is deterministic and keeps profile data local.
"""
from datetime import date
import re
import time

from .knowledge import INFANT_RECIPES, MATERNAL_RECIPES, SOURCES, infant_targets, maternal_targets

STOP = set("a an the i im i'm my me to of for and or is it in on with what how can do does should be am are this that so but at any some about give need want".split())


def tokens(text):
    return {t for t in re.findall(r"[a-z0-9₹]+", str(text).lower()) if t not in STOP and len(t) > 1}


def months_between(birth, today=None):
    if not birth:
        return None
    if isinstance(birth, str):
        birth = date.fromisoformat(birth)
    today = today or date.today()
    return (today.year - birth.year) * 12 + today.month - birth.month - (today.day < birth.day)


# ---------------------------------------------------------------------------
# Scenario library
# ---------------------------------------------------------------------------
P = {}

P[("materna", "optimizer")] = [
    dict(id="iron-fatigue", label="Low iron & exhausted", category="Anaemia · Energy",
         prompt="I'm exhausted all the time and my iron is low. Give me a quick vegetarian dinner under 30 minutes.",
         keywords="iron anaemia anemia hb haemoglobin hemoglobin tired exhausted fatigue dinner quick vegetarian 30 minutes weak dizzy",
         focus=["iron", "folate", "vitc"], recipes=["chana-palak", "palak-moong-chilla", "amla-beet-smoothie", "rajma-brown-rice"],
         intent=[("Goal", "Raise iron intake"), ("Mood", "Exhausted"), ("Time", "≤ 30 min"), ("Meal", "Dinner")],
         summary="Here are three vegetarian, iron-forward options. Each pairs plant iron with vitamin C so you absorb more of it. The top pick alone covers about a fifth of your daily iron target.",
         plan=["Take your IFA tablet 2 hours after dinner, never with tea, coffee or the calcium tablet.", "Add a lemon wedge or amla to every dal or sabzi this week.", "Re-check haemoglobin at your next ANC visit (usually 4–6 weeks)."]),
    dict(id="nausea", label="Morning sickness", category="Nausea · First trimester",
         prompt="Morning sickness is terrible, nothing stays down. Suggest something bland I can actually eat.",
         keywords="nausea vomiting morning sickness bland nothing stays down queasy throw up sick smell first trimester",
         focus=["kcal", "protein"], recipes=["lemon-ginger-poha", "masoor-khichdi", "coconut-upma", "jeera-buttermilk"],
         intent=[("Goal", "Keep food down"), ("Mood", "Queasy"), ("Texture", "Bland, dry, room-temperature"), ("Portion", "Small & frequent")],
         summary="When you're nauseous, eating something matters more than the perfect nutrient mix. These options are dry or bland, low-smell, and ready in under 25 minutes. Ginger and lemon have the best evidence for easing nausea.",
         plan=["Keep plain khakhra or roasted chana by the bed; eat a few before getting up.", "Have 5–6 mini-meals; sip fluids between meals, not with them.", "Call your doctor if you can't keep fluids down for 24 hours or pass very little urine (risk of hyperemesis)."]),
    dict(id="gdm-sweet", label="Sweet craving with GDM", category="Gestational diabetes · Craving",
         prompt="I'm craving something sweet but I have gestational diabetes. What can I have?",
         keywords="sweet craving dessert sugar gestational diabetes gdm glucose blood sugar mithai chocolate",
         focus=["protein", "fiber", "calcium"], recipes=["hung-curd-berries", "makhana-trail", "ragi-date-porridge"],
         intent=[("Craving", "Sweet"), ("Condition", "Gestational diabetes"), ("Goal", "Low glycaemic load"), ("Meal", "Snack")],
         summary="You don't have to fight the craving. Pair the sweetness with protein, fat and fibre so glucose rises slowly. All three options keep added sugar near zero; the porridge uses the GDM swap automatically.",
         plan=["Check glucose 1 hour after trying a new snack to learn your own response.", "Eat sweet snacks after a meal or a 10-minute walk, not on an empty stomach.", "Pick jamun, guava, apple or berries over mango, chikoo and grapes."]),
    dict(id="heartburn", label="Night-time heartburn", category="Third trimester · Reflux",
         prompt="Third trimester and I get heartburn every night. Light dinner ideas please.",
         keywords="heartburn acidity acid reflux burning chest night dinner light third trimester indigestion gas bloating",
         focus=["fiber", "protein"], recipes=["jeera-dalia", "lauki-chana-jowar", "masoor-khichdi", "jeera-buttermilk"],
         intent=[("Symptom", "Heartburn"), ("Trimester", "Third"), ("Meal", "Light dinner"), ("Avoid", "Fried, spicy, citrus at night")],
         summary="These dinners are soft, low-fat and mildly spiced, so less acid pushes upward when your growing uterus presses on your stomach. Eat 2–3 hours before lying down.",
         plan=["Make dinner the smallest meal; move calories to breakfast and lunch.", "Sleep with your head end raised 10–15 cm.", "Sip chaas or cold milk if burning starts. Ask your doctor before using antacids."]),
    dict(id="lactation", label="Breastfeeding energy", category="Lactation · Postpartum",
         prompt="I'm breastfeeding my 2-month-old. I need meals that support milk supply and keep my energy up.",
         keywords="breastfeeding lactation milk supply nursing feeding baby postpartum energy new mom tired",
         focus=["kcal", "protein", "calcium", "omega3"], recipes=["paneer-bajra-roti", "methi-flax-laddoo", "methi-thepla", "jeera-dalia"],
         intent=[("Stage", "Lactating"), ("Goal", "Energy + milk supply"), ("Extra need", "+600 kcal, +17 g protein"), ("Style", "One-hand, batchable")],
         summary="Breastfeeding raises your needs above pregnancy: about 600 kcal more, 17 g more protein and 1,200 mg calcium a day. These options are dense, batch-friendly, and many can be eaten one-handed during a feed.",
         plan=["Keep a water bottle at each feeding spot; aim for 3–3.5 L a day.", "Prep a jar of laddoos on Sunday for night feeds.", "Continue calcium and iron supplements for 6 months postpartum if prescribed."]),
    dict(id="budget-protein", label="₹150/day protein plan", category="Budget · Protein",
         prompt="I'm on a ₹150 a day food budget. Protein-rich meals for the week?",
         keywords="budget cheap affordable money cost rupees ₹150 150 protein week low cost economical",
         focus=["protein", "iron", "fiber"], recipes=["palak-moong-chilla", "rajma-brown-rice", "steamed-sprout-chaat", "egg-bhurji-wrap", "chana-palak"],
         intent=[("Budget", "₹150 / day"), ("Goal", "Protein-rich"), ("Horizon", "Weekly rotation"), ("Strategy", "Pulses + millets + seasonal greens")],
         summary="Pulses are the cheapest protein in India, around ₹1 per gram of protein. These three meals total about ₹92 and give roughly 49 g of protein, leaving room for milk, curd and fruit within ₹150.",
         plan=["Buy dals, rajma, chana and millets in 1 kg packs; it saves 15–20%.", "Sprout moong at home (₹8 a serving against ₹30 ready-made); always steam it.", "Rotate: Mon/Thu chilla · Tue/Fri rajma · Wed/Sat chana palak · Sun khichdi."]),
    dict(id="low-mood", label="Feeling low & anxious", category="Mood-aware · Comfort",
         prompt="Feeling low and anxious today. I want comfort food that's still healthy.",
         keywords="sad low mood anxious anxiety stress stressed comfort crying down depressed overwhelmed emotional feel",
         focus=["omega3", "folate", "iron", "kcal"], recipes=["masoor-khichdi", "ragi-date-porridge", "tofu-millet-pulao", "baked-fish-quinoa"],
         intent=[("Mood", "Low & anxious"), ("Want", "Comfort, warm"), ("Nutrients", "Omega-3, magnesium, B-vitamins, tryptophan"), ("Effort", "Low")],
         summary="I'm sorry today feels heavy. Warm, familiar food does help, and these picks add nutrients linked to mood: omega-3, magnesium, folate and complex carbs that support serotonin. None takes more than 30 minutes or much thought.",
         plan=["Eat something within an hour of waking; skipped meals worsen anxiety.", "A 10-minute walk in daylight after lunch helps more than most foods.", "If low mood lasts more than 2 weeks, tell your doctor. Perinatal depression is common and treatable. In India, Tele-MANAS (14416) is free and 24×7."]),
]

P[("materna", "helper")] = [
    dict(id="caffeine", label="Is chai / coffee safe?", category="Food safety",
         prompt="Is it safe to drink tea and coffee during pregnancy? How much is okay?",
         keywords="tea chai coffee caffeine safe drink cola energy drink green tea",
         summary="Yes, in moderation. Keep caffeine under 200 mg a day. That's about 2 cups of regular chai, or 1 cup of filter coffee plus 1 chai.",
         sections=[("Caffeine in common drinks", ["Masala chai (150 ml): 30–50 mg", "Filter coffee (150 ml): 80–120 mg", "Instant coffee (1 tsp): 60–80 mg", "Green tea: 25–35 mg · Cola (330 ml): 35–40 mg", "Dark chocolate (25 g): ~20 mg"]),
                   ("Why the limit", ["Caffeine crosses the placenta, and the baby can't break it down efficiently.", "Above 200 mg a day is associated with a higher risk of low birth weight."]),
                   ("Tip for anaemia", ["Tea and coffee block iron absorption. Drink them 1–2 hours away from meals and your IFA tablet."])],
         today=["Switch your second chai to a half-cup", "Try jeera water, nimbu pani or chaas in the afternoon"],
         redflags=["Palpitations or bad headaches after caffeine. Cut back and tell your doctor."],
         sources=["acog_caffeine", "icmr"]),
    dict(id="avoid-foods", label="Foods to avoid", category="Food safety",
         prompt="Which foods should I avoid during pregnancy?",
         keywords="avoid foods unsafe not eat list papaya pineapple raw fish sushi alcohol cheese street food",
         summary="Avoid foods that can carry listeria, salmonella or toxoplasma, foods high in mercury, and alcohol. Most Indian home cooking is safe when it's freshly cooked and served hot.",
         sections=[("Avoid", ["Alcohol in any amount", "Unpasteurised milk and soft cheese made from it", "Raw or runny eggs (homemade mayo, half-fry)", "Raw sprouts: always steam or cook them", "Undercooked meat; liver (too much vitamin A)", "High-mercury fish: shark, swordfish, king mackerel (surmai), tilefish"]),
                   ("Be careful with", ["Street chutneys, pani-puri water, cut fruit sold outdoors", "Unripe or semi-ripe papaya (latex); ripe papaya in moderation is fine", "Leftovers older than 24 hours; reheat until steaming", "Herbal supplements and kadhas: ask your doctor first"]),
                   ("Safe and encouraged", ["Low-mercury fish 2–3 times a week (rohu, pomfret, salmon, sardine)", "Paneer and curd made from boiled or pasteurised milk", "Well-cooked eggs, dals, millets, seasonal vegetables and fruit"])],
         today=["Wash all produce under running water", "Keep cooked and raw food separate in the fridge"],
         redflags=["Fever, body ache or diarrhoea after a risky food. Call your doctor; listeriosis needs prompt treatment."],
         sources=["fda_food", "fda_fish", "icmr"]),
    dict(id="anaemia", label="Hb is low — what now?", category="Anaemia · Supplements",
         prompt="My Hb is 10.2. What should I eat, and when should I take my iron tablet?",
         keywords="hb haemoglobin hemoglobin anaemia anemia iron tablet ifa low blood report 10 ferritin",
         summary="An Hb of 10.2 g/dL in pregnancy counts as mild anaemia (below 11 g/dL). It's common and very treatable: take your IFA tablet daily, time it well, and eat iron-rich food with vitamin C.",
         sections=[("Taking the IFA tablet", ["Take it daily as prescribed; Anaemia Mukt Bharat recommends at least 180 days in pregnancy.", "Best on an empty stomach or 1 hour before a meal, with lemon water or amla.", "Keep tea, coffee, milk and the calcium tablet 2 hours away from it.", "Black stools are normal. For constipation, see the fibre tips."]),
                   ("Iron-rich Indian foods", ["Rajma, chana, masoor, soybean: about 5–8 mg per cup cooked", "Bajra, ragi, poha (flattened rice), garden cress (halim) seeds", "Spinach, methi, amaranth (chaulai), drumstick leaves", "Eggs, fish and chicken (heme iron is absorbed best)"]),
                   ("Absorption boosters", ["Vitamin C at the same meal: lemon, amla, guava, tomato", "Cook in a cast-iron kadhai: it can add 1–2 mg iron per serving"])],
         today=["Add lemon to lunch and dinner", "Move your chai to 4 pm", "Book an Hb re-test in 4 weeks"],
         redflags=["Hb below 9 g/dL, breathlessness, a racing heart or fainting. See your doctor promptly; IV iron may be needed."],
         sources=["amb", "who_anc", "icmr"]),
    dict(id="weight-gain", label="How much weight to gain?", category="Growth · Weight",
         prompt="How much weight should I gain during pregnancy?",
         keywords="weight gain kg kilos bmi heavy fat gaining much how many overweight underweight",
         summary="Healthy gain depends on your pre-pregnancy BMI. For a normal BMI it's 11.5–16 kg in total, mostly in the second and third trimesters (about 0.4 kg a week).",
         sections=[("Recommended total gain (IOM 2009)", ["Underweight (BMI < 18.5): 12.5–18 kg", "Normal (18.5–24.9): 11.5–16 kg", "Overweight (25–29.9): 7–11.5 kg", "Obese (≥ 30): 5–9 kg"]),
                   ("What makes up the weight", ["Baby ~3.3 kg · placenta ~0.7 kg · amniotic fluid ~0.8 kg", "Extra blood and fluid ~2.5 kg · uterus and breast tissue ~1.4 kg", "Energy stores for breastfeeding ~3 kg"]),
                   ("Pacing", ["First trimester: 0.5–2 kg in total", "After that: about 0.35–0.5 kg a week for a normal BMI"])],
         today=["Weigh yourself once a week, same time, same scale", "Log it in your MaternaAI journal to see the trend line"],
         redflags=["Sudden gain of more than 1 kg in a week with swelling of the face or hands, or headache. Check your BP the same day (pre-eclampsia warning)."],
         sources=["iom_weight", "who_anc"]),
    dict(id="enough-milk", label="Is baby getting enough milk?", category="Breastfeeding",
         prompt="My baby is 2 months old. How do I know if they're getting enough breast milk?",
         keywords="enough milk breast milk breastfeeding baby getting supply low diapers wet hungry feeding cluster",
         summary="Watch the output and the growth rather than the clock. Six or more wet nappies a day, steady weight gain, and a content baby after most feeds mean they're getting enough.",
         sections=[("Reassuring signs", ["6+ heavy wet nappies and 3+ yellow stools a day (in the early weeks)", "Weight gain of about 150–200 g a week in the first 3 months", "You hear swallowing; your breasts feel softer after a feed", "Baby is alert and meeting milestones"]),
                   ("Normal but worrying-looking", ["Cluster feeding in the evening", "Growth spurts around 3 weeks, 6 weeks and 3 months, when baby wants to feed more often", "Breasts feeling less full after 6–8 weeks: supply has adjusted, not dropped"]),
                   ("Boost supply", ["Feed on demand, 8–12 times in 24 hours, including at night", "Skin-to-skin contact; offer both breasts", "Eat and drink enough: about +600 kcal and 3+ L of fluids"])],
         today=["Count wet nappies for 24 hours", "Plan a weight check at the next vaccination visit"],
         redflags=["Fewer than 4 wet nappies a day, dark urine, sunken soft spot, lethargy, or no weight gain. See your paediatrician the same day."],
         sources=["cdc_bf", "iap"]),
    dict(id="constipation", label="Constipation relief", category="Digestion",
         prompt="I'm constipated. What can help?",
         keywords="constipation constipated hard stool poop motion bowel piles hemorrhoids bloated fiber",
         summary="Constipation is very common in pregnancy: hormones slow the gut, and iron tablets add to it. Build up fibre to 25–30 g a day, drink more water and keep moving.",
         sections=[("Food first", ["Whole grains: dalia, oats, millets instead of maida", "2–3 servings of fruit, especially guava, pear, papaya (ripe) and prunes", "Pulses daily and plenty of vegetables, skins on where possible", "1 tsp soaked chia or flax in curd"]),
                   ("Habits", ["2.5–3 L of water; a warm glass on waking", "A 20–30 minute walk daily", "Don't strain; a small footstool under your feet helps"]),
                   ("Ask your doctor about", ["Isabgol (psyllium husk), which is generally considered safe", "Switching your iron formulation if it's the trigger"])],
         today=["Start the day with warm water and 2 soaked prunes", "Swap one white-rice meal for dalia"],
         redflags=["Blood in stool, severe abdominal pain, or no motion for more than 4 days. Contact your doctor."],
         sources=["nhs_constipation", "icmr"]),
    dict(id="fasting", label="Fasting during Navratri?", category="Culture · Fasting",
         prompt="Can I fast during Navratri while pregnant?",
         keywords="fast fasting navratri ramadan roza vrat karva chauth ekadashi upvas skip meals",
         summary="Most doctors advise against full or waterless fasts in pregnancy. A modified phalahari vrat with regular meals is usually fine if your pregnancy is uncomplicated and your doctor agrees.",
         sections=[("Safer vrat pattern", ["Eat every 3 hours. Don't skip meals.", "Sabudana khichdi with peanuts, rajgira or kuttu roti with curd, sweet potato chaat", "Makhana, fruit, milk, coconut water and chaas for snacks", "Plenty of water: dehydration can trigger contractions"]),
                   ("Avoid fasting if", ["You have gestational diabetes, anaemia, low weight gain, or a high-risk pregnancy", "You are in the third trimester"]),
                   ("Ramadan / roza", ["Many scholars exempt pregnant and breastfeeding women; discuss it with your family and doctor", "If you do fast: a balanced suhoor, 2–3 L of fluids between iftar and suhoor, and break the fast if unwell"])],
         today=["Discuss your fasting plan at your next ANC visit", "Keep a fruit and dates pouch in your bag"],
         redflags=["Dizziness, reduced baby movements, headache, or dark urine. Break the fast immediately and seek care."],
         sources=["nhs_fasting", "who_anc", "icmr"]),
]

P[("tinybites", "optimizer")] = [
    dict(id="iron-7m", label="Iron-rich purées (7 m)", category="Iron · Vegetarian",
         prompt="My 7-month-old needs more iron. Give me vegetarian purée ideas.",
         keywords="iron anaemia anemia purée puree vegetarian 7 month seven months pale low hb",
         focus=["iron", "zinc"], recipes=["spinach-lentil-mash", "ragi-banana-mash", "moong-dal-puree", "rajma-rice-mash"],
         intent=[("Age", "7 months"), ("Goal", "Iron & zinc"), ("Diet", "Vegetarian"), ("Texture", "Purée → thick mash")],
         summary="From 6 months a baby's iron stores run low, and breast milk alone no longer covers the 11 mg a day they need. That makes iron the top nutrient for complementary food. These three dishes give about a third of that target together.",
         plan=["Offer an iron food at least twice a day.", "Add a vitamin C food (tomato, orange, guava pulp) to the same meal.", "Keep cow's milk out of meals until 12 months; it lowers iron absorption."]),
    dict(id="allergen-week", label="Allergen intro plan", category="Allergens · Prevention",
         prompt="How do I introduce peanut and egg safely? Give me a first-week allergen plan.",
         keywords="allergen allergy peanut egg introduce introduction plan sesame fish wheat first week safely",
         focus=["protein"], recipes=["peanut-ragi", "egg-sweet-potato", "tahini-pumpkin", "dalia-apple"],
         intent=[("Goal", "Early allergen introduction"), ("Allergens", "Peanut · Egg"), ("Rule", "One new allergen at a time"), ("Window", "Morning, 2 h watch")],
         summary="Introducing peanut and egg early (around 6 months, once solids are going) lowers the chance of allergy. Introduce one allergen at a time, in the morning, then keep it in the diet 2–3 times a week.",
         plan=["Day 1–2: ½ tsp peanut thinned in ragi → 1 tsp · Day 3: rest", "Day 4–5: ¼ well-cooked egg → ½ egg · Day 6: rest", "Day 7: repeat both; from week 2, give each 2–3 times a week", "If baby has severe eczema or a known egg allergy, see the paediatrician before starting peanut."]),
    dict(id="constipation-baby", label="Constipation after solids", category="Digestion",
         prompt="Baby got constipated after starting solids. What should I cook?",
         keywords="constipation constipated hard poop stool potty straining solids started",
         focus=["fiber"], recipes=["pear-prune-puree", "dalia-apple", "soft-khichdi"],
         intent=[("Symptom", "Constipation"), ("Goal", "Fibre + fluid"), ("Swap", "Fewer bananas and rice cereal"), ("Texture", "Smooth")],
         summary="Hard stools often appear when solids start, especially with lots of banana, rice cereal or too little fluid. The 'P' fruits (pear, prune, plum, papaya) plus whole grains usually help within 2–3 days.",
         plan=["Offer sips of water from an open cup with meals (about 60–120 ml a day at 6–12 months).", "Swap banana for pear or papaya this week.", "Gentle tummy massage and bicycle legs after a bath."]),
    dict(id="blw-9m", label="Finger foods (BLW, 9 m)", category="Baby-led weaning",
         prompt="Finger foods for my 9-month-old who refuses spoon feeding.",
         keywords="finger food blw baby led weaning refuses spoon self feed 9 month nine months grab chew",
         focus=["iron", "kcal"], recipes=["mini-idli", "ragi-oat-pancake", "carrot-beet-sticks", "chickpea-avocado"],
         intent=[("Age", "9 months"), ("Behaviour", "Refuses spoon"), ("Format", "Soft finger foods"), ("Skill", "Palmar → pincer grasp")],
         summary="Spoon refusal at 9 months is often a bid for independence, not a feeding problem. Soft, finger-length foods that squash between your fingers let your baby take control while staying safe.",
         plan=["Cut food into finger-length sticks, or pea-sized pieces once the pincer grasp appears.", "Always seat baby upright and stay within arm's reach.", "Gagging is normal and protective. Choking is silent: learn infant first aid."]),
    dict(id="teething", label="Teething & fussy", category="Comfort · Teething",
         prompt="Baby is teething and fussy. Any cold, soothing foods?",
         keywords="teething teeth gums fussy cranky sore cold soothing drooling",
         focus=["calcium", "vitc"], recipes=["curd-rice-cucumber", "mango-curd-mash", "carrot-beet-sticks"],
         intent=[("Symptom", "Teething"), ("Want", "Cool, soft"), ("Appetite", "Reduced"), ("Avoid", "Hard, frozen chunks")],
         summary="Cold, smooth food soothes sore gums and keeps calories up when the appetite dips. Serve it cool rather than icy, and keep portions small and frequent.",
         plan=["Chill a clean, wet muslin cloth for baby to chew between meals.", "Offer extra milk feeds; appetite returns once the tooth erupts.", "Avoid teething gels with benzocaine and amber necklaces."]),
    dict(id="quick-veg", label="10-minute veg meals", category="Busy parents",
         prompt="Quick meals I can make in 10 minutes for my 10-month-old. We're a vegetarian family.",
         keywords="quick fast 10 minutes busy vegetarian family meals working parents easy time",
         focus=["protein", "kcal", "calcium"], recipes=["paneer-pea-mash", "chickpea-avocado", "ragi-banana-mash"],
         intent=[("Time", "≤ 10 min"), ("Diet", "Vegetarian"), ("Age", "10 months"), ("Approach", "Family-food adaptation")],
         summary="By 10 months your baby can eat most of what the family eats, mashed and without added salt. These three dishes take under 10 minutes and cover protein, energy and calcium.",
         plan=["Before you add salt to the family pot, set aside a portion for baby.", "Batch-cook dal and freeze it in ice-cube trays (keeps 1 month).", "Keep boiled chickpeas and paneer ready in the fridge for quick meals."]),
    dict(id="weight-low", label="Low weight gain", category="Growth · Energy",
         prompt="Baby's weight is below the curve. Suggest calorie-dense, healthy foods.",
         keywords="weight low underweight gain calorie dense thin small growth curve percentile not gaining",
         focus=["kcal", "protein"], recipes=["soft-khichdi", "chickpea-avocado", "peanut-ragi", "fish-rice-mash"],
         intent=[("Concern", "Weight below curve"), ("Goal", "Energy density"), ("Approach", "Add healthy fats"), ("Frequency", "+1 snack a day")],
         summary="To help a baby gain, make each bite count: add healthy fats (ghee, avocado, nut and seed butters) to foods they already accept, and add one more feed a day. Don't cut back on milk.",
         plan=["Add ½ tsp ghee or oil to each savoury meal (about +20 kcal each).", "Offer meals before milk feeds at this age (after 9 months).", "Re-weigh in 2–4 weeks; one reading alone doesn't show a trend."]),
]

P[("tinybites", "helper")] = [
    dict(id="start-solids", label="When to start solids?", category="Readiness",
         prompt="When should I start solids, and what are the readiness signs?",
         keywords="start solids when begin weaning readiness signs ready 4 months 6 months first food",
         summary="Start at around 6 months, and only when your baby shows all the readiness signs. Before 4 months is never recommended. Breast milk or formula stays the main food until 12 months.",
         sections=[("Readiness signs (all three)", ["Sits upright with little or no support and holds the head steady", "Brings hands, toys and food to the mouth", "Swallows food instead of pushing it back out with the tongue"]),
                   ("Not readiness signs", ["Waking at night more often", "Chewing fists (normal development)", "Watching you eat"]),
                   ("First foods in India", ["Ragi, moong dal water to thick dal, mashed khichdi", "Iron-rich foods early: lentils, ragi, egg (if your family eats it)", "Single foods first, but there's no need to wait days between non-allergen foods"])],
         today=["Record readiness signs in your TinyBites profile", "Buy a soft-tipped spoon and an open cup"],
         redflags=["Persistent tongue thrust after 7 months, or coughing and choking with every spoon. Talk to your paediatrician."],
         sources=["who_cf", "iap"]),
    dict(id="honey-salt", label="Honey, salt, cow's milk?", category="Food safety",
         prompt="Can I give honey, salt, sugar or cow's milk before 1 year?",
         keywords="honey salt sugar cow milk before 1 year one jaggery tea biscuits juice",
         summary="No honey before 12 months (botulism risk), no added salt or sugar, and no cow's milk as the main drink before 1 year. Small amounts of milk in cooking, curd and paneer are fine from 6 months.",
         sections=[("Avoid before 12 months", ["Honey, even in cooked food (Clostridium botulinum spores)", "Added salt: baby kidneys can't handle it, and family-food sodium adds up fast", "Added sugar, jaggery, biscuits, packaged juice", "Tea and coffee (they block iron absorption)", "Cow's milk as a drink (low in iron; can cause gut micro-bleeding)"]),
                   ("Fine from 6 months", ["Curd, paneer and ghee", "Small amounts of milk cooked into porridge", "Water from an open cup, a few sips with meals"]),
                   ("After 12 months", ["Full-fat cow's milk up to about 400–500 ml a day", "A little salt in family food is OK; keep sugar minimal"])],
         today=["Set aside baby's portion before salting the family pot", "Check the labels on any packaged cereal for sugar"],
         redflags=["Constipation, weak cry, poor feeding and floppiness after honey. This is an emergency: go to hospital."],
         sources=["cdc_avoid", "who_cf"]),
    dict(id="how-much", label="How much should baby eat?", category="Portions",
         prompt="How much should my 8-month-old eat in a day?",
         keywords="how much eat portion quantity amount meals day 8 month eight months enough per day",
         summary="At 6–8 months, aim for 2–3 meals a day of about 2–3 tablespoons, building to ½ cup (125 ml). From 9–11 months it's 3–4 meals plus 1–2 snacks. Follow your baby's hunger cues; they regulate well.",
         sections=[("By age (WHO)", ["6–8 m: 2–3 meals, about 200 kcal/day from food, thick purée → mash", "9–11 m: 3–4 meals + 1–2 snacks, about 300 kcal/day, finely chopped, finger foods", "12–23 m: 3–4 meals + 1–2 snacks, about 550 kcal/day, family foods"]),
                   ("A day at 8 months", ["Morning milk → ragi porridge (3–4 tbsp)", "Midday: khichdi with vegetables and ghee (¼–½ cup)", "Evening: fruit mash or paneer-pea mash", "Milk feeds on demand (about 4–5 times a day)"]),
                   ("Hunger and fullness cues", ["Hungry: leans forward, opens mouth, gets excited", "Full: turns head away, closes mouth, plays with food"])],
         today=["Log today's meals in Feeding Journey to see food-group diversity", "Offer at least 5 of the 8 food groups this week"],
         redflags=["Persistent refusal of all solids with weight loss, or frequent vomiting. Talk to your paediatrician."],
         sources=["who_cf", "iap"]),
    dict(id="allergy-signs", label="Allergy signs & action", category="Allergens · Emergency",
         prompt="What are the signs of a food allergy, and what do I do if there's a reaction?",
         keywords="allergy allergic reaction signs rash hives swelling vomiting anaphylaxis what do emergency",
         summary="Most reactions appear within minutes to 2 hours. Hives or a few spots around the mouth are mild. Swelling of the face or tongue, repeated vomiting, wheezing, or sudden floppiness are an emergency.",
         sections=[("Mild to moderate", ["A few hives or redness around the mouth or face", "One vomit, mild tummy upset", "→ Stop the food, photograph the rash, call your paediatrician"]),
                   ("Severe (anaphylaxis): call 112 / 108", ["Swollen lips, tongue or face; noisy breathing, wheeze, persistent cough", "Repeated vomiting, pale and floppy, unusually sleepy", "→ Lay the baby flat (on the side if vomiting) and get emergency help"]),
                   ("After a reaction", ["Record it in TinyBites as 'Reaction'; that allergen is then excluded from agent suggestions", "Don't re-try that food until an allergist advises it"])],
         today=["Save 108 / 112 and your paediatrician's number", "Introduce new allergens in the morning only"],
         redflags=["Any breathing difficulty or floppiness. Emergency."],
         sources=["niaid_peanut", "iap"]),
    dict(id="growth-check", label="Is growth on track?", category="Growth",
         prompt="Is my baby's growth on track?",
         keywords="growth on track weight height length percentile curve normal chart who centile",
         summary="Growth is judged by the trend across several measurements, not a single number. A baby who follows their own centile line on the WHO chart is usually growing well, even if that line is the 15th.",
         sections=[("How to read it", ["Between the 3rd and 97th centile is within the normal range", "Crossing 2 major centile lines (down or up) is worth a check-up", "Length and weight should broadly track together"]),
                   ("Typical gain", ["0–3 m: about 150–200 g a week", "3–6 m: about 100–150 g a week", "6–12 m: about 70–90 g a week; birth weight roughly triples by 12 months"])],
         today=["Record weight and length from each vaccination visit in TinyBites", "Use the same scale when possible"],
         redflags=["Weight falling across 2 centile lines, no weight gain for a month, or signs of dehydration. See your paediatrician."],
         sources=["who_growth", "iap"]),
    dict(id="choking", label="Choking prevention", category="Safety",
         prompt="How do I prevent choking? Which foods are risky?",
         keywords="choking choke gag gagging risky foods safe nuts grapes prevention cpr",
         summary="Gagging is a normal, noisy reflex while babies learn to eat. Choking is silent and blocks the airway. Prevent it with soft textures, safe shapes, upright seating, and staying close.",
         sections=[("High-risk foods (under 4 years, unless modified)", ["Whole nuts and peanuts: use smooth nut butter thinned into food instead", "Whole grapes, cherry tomatoes, chana: quarter or flatten them", "Raw carrot, apple chunks: steam or grate", "Popcorn, hard candy, chunks of meat or cheese, sticky spoonfuls of nut butter"]),
                   ("Safe habits", ["Baby seated upright, never eating while lying down, crawling or in a moving car", "Squish test: the food should mash between your thumb and finger", "Never leave the baby alone while eating"]),
                   ("Gagging vs choking", ["Gagging: coughing, red face, noise. Stay calm and let the baby work it out.", "Choking: silent, can't cry, turning blue. Give back blows and chest thrusts and call 112."])],
         today=["Watch a 10-minute infant first-aid video (Indian Red Cross / AHA)", "Check your snack drawer for whole nuts"],
         redflags=["Any choking episode, even if resolved. Get a medical review if coughing persists."],
         sources=["cdc_choking", "iap"]),
    dict(id="drops", label="Vitamin D / iron drops?", category="Supplements",
         prompt="Does my baby need vitamin D or iron drops?",
         keywords="vitamin d drops iron drops supplement multivitamin sunlight need give",
         summary="Most breastfed babies need vitamin D drops (400 IU a day) from the first days of life until 12 months. Iron drops depend on the feeding type, prematurity and diet; your paediatrician decides.",
         sections=[("Vitamin D", ["Breast milk is low in vitamin D, even in sunny India", "400 IU daily from birth to 1 year (IAP and AAP)", "Formula-fed babies drinking more than 1 L a day may not need extra"]),
                   ("Iron", ["Exclusively breastfed term babies: IAP suggests 1 mg/kg/day from 4–6 months, or iron-rich foods", "Preterm or low-birth-weight babies: drops from 2 weeks to 1 year", "Iron-rich complementary food remains essential after 6 months"]),
                   ("How to give", ["Drop it on the nipple or into the cheek, not the back of the throat", "Iron drops can darken stools, which is harmless"])],
         today=["Ask about drops at the next vaccination visit", "Add a supplement reminder to your phone"],
         redflags=["Never exceed the prescribed dose. Accidental iron overdose is dangerous: keep drops out of reach."],
         sources=["aap_vitd", "iap"]),
]

# ---------------------------------------------------------------------------
# Personalization helpers
# ---------------------------------------------------------------------------
ALLERGEN_WORDS = {
    "peanut": ["peanut", "groundnut", "mungfali"], "dairy": ["dairy", "milk", "lactose", "paneer", "curd", "ghee"],
    "egg": ["egg"], "gluten": ["gluten", "wheat", "celiac", "coeliac"], "fish": ["fish", "seafood"],
    "tree nut": ["almond", "cashew", "walnut", "tree nut", "nuts", "pista"], "soy": ["soy", "soya", "tofu"], "sesame": ["sesame", "til"],
}


def profile_allergens(profile):
    recorded = " ".join((profile.get("allergies") or []) + (profile.get("restrictions") or [])).lower()
    return {key for key, words in ALLERGEN_WORDS.items() if any(w in recorded for w in words)}


def diet_allows(profile_diet, recipe_diet):
    if profile_diet == "vegan":
        return recipe_diet == "vegan"
    if profile_diet == "vegetarian":
        return recipe_diet in {"veg", "vegan"}
    if profile_diet == "eggetarian":
        return recipe_diet in {"veg", "vegan", "egg"}
    return True


def report_flags(reports, stage):
    flags = []
    latest = {}
    for r in sorted(reports or [], key=lambda x: str(x.get("report_date") or "")):
        for k, v in (r.get("details") or {}).items():
            if isinstance(v, (int, float)):
                latest[k] = (v, r.get("report_date"), r.get("title"))
    if stage == "materna":
        if "hb" in latest:
            v, d, _ = latest["hb"]
            if v < 11:
                flags.append({"key": "anaemia", "level": "high" if v < 9 else "medium", "text": f"Hb {v:g} g/dL ({d}) is below the 11 g/dL pregnancy cut-off, so iron is prioritised."})
        if "ferritin" in latest and latest["ferritin"][0] < 30:
            flags.append({"key": "low-ferritin", "level": "medium", "text": f"Ferritin {latest['ferritin'][0]:g} ng/mL shows low iron stores."})
        if "fasting_glucose" in latest and latest["fasting_glucose"][0] >= 92:
            flags.append({"key": "gdm", "level": "medium", "text": f"Fasting glucose {latest['fasting_glucose'][0]:g} mg/dL meets the ≥ 92 GDM threshold, so low-GI options are preferred."})
        if "tsh" in latest and latest["tsh"][0] > 2.5:
            flags.append({"key": "thyroid", "level": "low", "text": f"TSH {latest['tsh'][0]:g} mIU/L is above the first-trimester reference. Take thyroxine on an empty stomach, 4 h away from iron and calcium."})
        if "vitamin_d" in latest and latest["vitamin_d"][0] < 20:
            flags.append({"key": "vitd", "level": "low", "text": f"Vitamin D {latest['vitamin_d'][0]:g} ng/mL is deficient, so calcium and vitamin D foods are emphasised."})
        if "systolic" in latest and latest["systolic"][0] >= 140:
            flags.append({"key": "bp", "level": "high", "text": f"BP {latest['systolic'][0]:g}/{latest.get('diastolic', ('?',))[0]} is raised. Low-sodium cooking is applied; contact your doctor."})
    else:
        if "hb" in latest and latest["hb"][0] < 11:
            flags.append({"key": "anaemia", "level": "medium", "text": f"Hb {latest['hb'][0]:g} g/dL is below the 11 g/dL infant cut-off, so iron-rich foods are prioritised."})
    return flags


def score(recipe, targets, focus, profile, flags):
    coverage = sum(min(1.0, recipe.get(n, 0) / max(targets.get(n, 1), 0.01)) for n in focus) / max(len(focus), 1)
    sensory = {s.lower() for s in profile.get("sensory") or []}
    bonus = 0.08 * len(sensory & set(recipe["tags"]))
    if profile.get("minutes") and recipe["minutes"] <= profile["minutes"]:
        bonus += 0.05
    if any(f["key"] == "anaemia" for f in flags) and "iron" in recipe["tags"]:
        bonus += 0.08
    if any(f["key"] == "gdm" for f in flags) and ("low-gi" in recipe["tags"] or "gdm" in recipe["tags"]):
        bonus += 0.08
    return max(55, min(98, round(62 + 120 * coverage * 0.25 + 100 * bonus * 0.6)))


def pick_recipes(stage, preset_ids, focus, profile, flags, age=None, limit=3):
    bank = MATERNAL_RECIPES if stage == "materna" else INFANT_RECIPES
    targets = maternal_targets(profile) if stage == "materna" else infant_targets(age)
    allergens = profile_allergens(profile)
    reactions = {r.lower() for r in profile.get("reactions") or []}
    diet = profile.get("diet") or "any"
    trace, chosen = [], []
    gdm = profile.get("conditions") and any("diabet" in c.lower() for c in profile["conditions"])
    ordered = list(dict.fromkeys(preset_ids + sorted(bank, key=lambda k: -sum(bank[k].get(n, 0) / max(targets.get(n, 1), .01) for n in focus))))
    for rid in ordered:
        r = bank[rid]
        hit = allergens & set(r["allergens"])
        if hit:
            if rid in preset_ids:
                trace.append(f"Removed “{r['name']}”: contains {', '.join(sorted(hit))} (recorded allergy)")
            continue
        if any(word in r["name"].lower() for word in reactions):
            trace.append(f"Removed “{r['name']}”: matches a recorded reaction")
            continue
        if not diet_allows(diet, r["diet"]):
            if rid in preset_ids:
                trace.append(f"Removed “{r['name']}”: not {diet}")
            continue
        if stage == "tinybites" and age is not None and r["age"] > max(age, 6):
            if rid in preset_ids:
                trace.append(f"Deferred “{r['name']}”: suited from {r['age']} months")
            continue
        item = {"id": rid, **{k: v for k, v in r.items()}}
        item["fit"] = score(r, targets, focus, profile, flags)
        item["coverage"] = {n: round(100 * r.get(n, 0) / targets[n]) for n in ("kcal", "protein", "iron", "calcium", "folate", "fiber", "zinc", "vitc") if targets.get(n) and n in r}
        if stage == "materna" and gdm and r.get("swap", "").lower().startswith("gestational"):
            item["applied_swap"] = r["swap"]
        chosen.append(item)
        if len(chosen) == limit:
            break
    chosen.sort(key=lambda x: -x["fit"])
    return chosen, trace, targets


def match(stage, kind, prompt, preset_id=None):
    presets = P[(stage, kind)]
    if preset_id:
        for p in presets:
            if p["id"] == preset_id:
                return p, 99
    words = tokens(prompt)
    best, best_score = None, 0
    for p in presets:
        keys = tokens(p["keywords"]) | tokens(p["label"])
        s = len(words & keys) + 0.5 * len(words & tokens(p["prompt"]))
        if s > best_score:
            best, best_score = p, s
    return best or presets[0], best_score


def describe_profile(stage, profile, age):
    bits = []
    if stage == "materna":
        phase = profile.get("mother_stage") or "pregnant"
        bits.append(f"Trimester {profile.get('trimester')}" if phase == "pregnant" else "Lactating" if phase == "lactating" else "Postpartum")
    else:
        bits.append(f"{age} months")
        if profile.get("texture_stage"):
            bits.append(profile["texture_stage"])
    bits.append(profile.get("diet") or "any diet")
    if profile.get("allergies"):
        bits.append("allergies: " + ", ".join(profile["allergies"]))
    if profile.get("conditions"):
        bits.append(", ".join(profile["conditions"]))
    return " · ".join(bits)


def run(stage, kind, prompt, profile, reports=None, preset_id=None, journal_summary=None):
    started = time.perf_counter()
    age = months_between(profile.get("birth_date")) if stage == "tinybites" else None
    flags = report_flags(reports, stage)
    if profile.get("family_allergies"):
        flags.append({"key": "family-allergy", "level": "low", "text": "Family history of " + ", ".join(profile["family_allergies"]) +
                      " allergy: still introduce early, but agree the first dose with your paediatrician."})
    preset, strength = match(stage, kind, prompt, preset_id)
    routed = "scenario" if strength >= 2 else "closest" if strength >= 1 else "general"
    trace = [
        {"step": "Understand request", "detail": f"Parsed {len(tokens(prompt))} key terms → intent “{preset['category'] if routed != 'general' else 'general nutrition guidance'}”"},
        {"step": "Load profile", "detail": describe_profile(stage, profile, age)},
        {"step": "Read medical reports", "detail": f"{len(reports or [])} report(s) · " + ("; ".join(f["text"].split(" (")[0] for f in flags) if flags else "no out-of-range values")},
    ]
    answer = {"agent": kind, "stage": stage, "routed": routed, "scenario": preset["id"] if routed != "general" else None,
              "category": preset["category"] if routed != "general" else "General guidance", "flags": flags,
              "prompt": prompt}
    name = (profile.get("name") or "").split(" ")[0]
    if kind == "optimizer":
        focus = preset["focus"] if routed != "general" else (["iron", "protein", "calcium"] if stage == "materna" else ["iron", "kcal", "protein"])
        if any(f["key"] == "anaemia" for f in flags) and "iron" not in focus:
            focus = ["iron", *focus]
        recipes, removed, targets = pick_recipes(stage, preset["recipes"] if routed != "general" else [], focus, profile, flags, age)
        trace.append({"step": "Query Foodoscope", "detail": f"Scored {len(MATERNAL_RECIPES if stage == 'materna' else INFANT_RECIPES)} curated recipes (IFCT estimates); live RecipeDB 2 matches are fetched next"})
        trace.append({"step": "Safety screening", "detail": (f"{len(removed)} option(s) removed · " if removed else "") + f"{len(recipes)} passed {'pregnancy' if stage == 'materna' else 'infant'} rules"})
        trace.append({"step": "Rank & explain", "detail": "Ranked by nutrient fit for " + ", ".join(focus) + "; preferences and time limits break ties"})
        intent = list(preset["intent"]) if routed != "general" else [("Goal", "Balanced, profile-aware options")]
        if profile.get("diet") and profile["diet"] != "any":
            intent.append(("Diet (profile)", profile["diet"].title()))
        if profile.get("allergies"):
            intent.append(("Allergies (profile)", ", ".join(profile["allergies"])))
        if profile.get("minutes"):
            intent.append(("Max cook time (profile)", f"{profile['minutes']} min"))
        if profile.get("sensory"):
            intent.append(("Likes (profile)", ", ".join(profile["sensory"][:3])))
        summary = preset["summary"] if routed != "general" else (
            f"I didn't find a specific scenario for that request, so here are the best-fitting options for {name or 'you'} today, ranked on {', '.join(focus)} against your daily targets.")
        if routed == "closest":
            summary = "Closest match: " + summary
        flag_note = " ".join(f["text"] for f in flags[:2])
        answer.update(summary=summary, report_note=flag_note, intent=intent, recipes=recipes, removed=removed,
                      targets={k: v for k, v in targets.items() if k in ("kcal", "protein", "iron", "calcium", "folate", "fiber", "zinc", "vitc")},
                      plan=preset["plan"] if routed != "general" else ["Log what you eat today so the agent can rank on your real gaps.", "Try one of the suggested scenarios for a deeper plan."],
                      foodoscope={"mode": "title", "q": recipes[0]["name"].split(" ")[0].lower() if recipes else "dal"},
                      followups=[p["prompt"] for p in P[(stage, kind)] if p["id"] != (preset["id"] if routed != "general" else None)][:3])
    else:
        trace.append({"step": "Retrieve guidance", "detail": ("Matched evidence from " + ", ".join(SOURCES[s][0].split(":")[0] for s in preset["sources"][:3])) if routed != "general" else "No reviewed topic matched; answering from profile only"})
        trace.append({"step": "Personalize", "detail": "Applied profile stage, diet and report values"})
        if routed == "general":
            summary = ("I couldn't match that question to one of my reviewed topics, so I won't guess. Here's what I can say from your profile, plus related questions I can answer in depth. "
                       "For anything about symptoms or medication, your doctor or paediatrician is the right person.")
            sections = [("From your profile", [describe_profile(stage, profile, age)] + [f["text"] for f in flags]),
                        ("Topics I cover in depth", [p["label"] for p in P[(stage, kind)]])]
            answer.update(summary=summary, sections=sections, today=[], redflags=[], sources=[], confidence="Low: outside reviewed topics")
        else:
            sections = [list(s) for s in preset["sections"]]
            personal = []
            if preset["id"] == "weight-gain" and profile.get("height_cm") and profile.get("pre_weight_kg"):
                bmi = profile["pre_weight_kg"] / (profile["height_cm"] / 100) ** 2
                band = "underweight" if bmi < 18.5 else "normal" if bmi < 25 else "overweight" if bmi < 30 else "obese"
                rng = {"underweight": "12.5–18", "normal": "11.5–16", "overweight": "7–11.5", "obese": "5–9"}[band]
                personal.append(f"Your pre-pregnancy BMI is {bmi:.1f} ({band}), so your target total gain is {rng} kg.")
                if profile.get("current_weight_kg"):
                    personal.append(f"So far you've gained {profile['current_weight_kg'] - profile['pre_weight_kg']:+.1f} kg.")
            if preset["id"] == "anaemia":
                hb = next((f for f in flags if f["key"] == "anaemia"), None)
                if hb:
                    personal.append(hb["text"])
            if preset["id"] == "growth-check" and journal_summary and journal_summary.get("weights"):
                w = journal_summary["weights"]
                personal.append(f"You've logged {len(w)} weight readings; the latest is {w[-1]['value']} kg on {w[-1]['day']}.")
            if stage == "tinybites" and age is not None:
                personal.append(f"Baby is {age} months old.")
            if personal:
                sections.insert(0, ("For you", personal))
            answer.update(summary=("Closest match: " if routed == "closest" else "") + preset["summary"], sections=sections,
                          today=preset["today"], redflags=preset["redflags"],
                          sources=[{"label": SOURCES[s][0], "url": SOURCES[s][1]} for s in preset["sources"]],
                          confidence="High: consistent across " + str(len(preset["sources"])) + " guideline sources" if routed == "scenario" else "Medium: closest reviewed topic")
        answer["followups"] = [p["prompt"] for p in P[(stage, kind)] if p["id"] != answer.get("scenario")][:3]
    answer["trace"] = trace
    answer["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 1)
    answer["disclaimer"] = "Nutrient values are planning estimates (IFCT/RecipeDB). This is guidance, not a diagnosis; check with your doctor or paediatrician."
    return answer


def presets(stage, kind):
    return [{"id": p["id"], "label": p["label"], "prompt": p["prompt"], "category": p["category"]} for p in P[(stage, kind)]]
