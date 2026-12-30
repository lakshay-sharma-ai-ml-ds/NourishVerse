# Build plan and endpoint inventory

1. Local same-origin responsive frontend and FastAPI service. PostgreSQL owns
   accounts, consent, profiles, sessions, collaborations, plans and journals.
2. Backend-only Foodoscope gateway with cached JSON and provenance.
3. Deterministic eligibility and constraint screening before optimization.
4. Stage-specific workspaces with planning, groceries and tracking.
5. Contract tests, live campus smoke checks and ZIP packaging.

| Source | Method and exact path | Parameters |
|---|---|---|
| Starter Guide | GET /recipe2-api/recipe/recipeofday | none |
| Starter Guide | GET /recipe2-api/recipe-bytitle/recipeByTitle | title, page, limit |
| Starter Guide | GET /recipe2-api/recipe-diet/recipe-diet | diet, page, limit |
| Starter Guide | GET /recipe2-api/recipes-calories/calories | minCalories, maxCalories, page, limit |
| Starter Guide | GET /flavordb/food/by-alias | food_pair |
| Starter Guide | GET /flavordb/molecules_data/by-flavorProfile | flavor_profile, page, size |
| Supplied CocktailDB collection | POST /cocktaildb/cocktailRecipe-search/myBar | query page, page_size and JSON ingredients array |

The supplied myBar primary request also repeats page and page_size in its JSON.
Its saved 200 example supplies pagination in the URL and only ingredients in
the body. The client uses that saved 200 request contract. The collection uses
an inherited Bearer token. RecipeDB and FlavorDB collections were unavailable.

The Student Guide documents optional MCP exploration at
http://cosylab.iiitd.edu.in:8765/mcp. The app uses direct REST at the port-6969
gateway with the issued Bearer key. No runtime assistant dependency.

## Frontend design update

The landing page now introduces two experiences, with separate artwork and
authentication. The profiles share responsive navigation and a recipe detail
page. The maternal workspace uses reference intake views and selectable sensory
preferences. The infant workspace uses a readiness summary, feeding milestones,
food introduction history, and charts based on recorded measurements.

## Agent & dashboard update (Fork-IT final)

| Source | Method and exact path | Used for |
|---|---|---|
| API_REFERENCE.md + saved Postman example | GET /recipe2-api/search-recipe/{id} | Ingredients + instructions on recipe open |
| API_REFERENCE.md + saved Postman example | GET /recipe2-api/protein/protein-range | Agent discovery mode `protein` |
| API_REFERENCE.md + saved Postman example | GET /recipe2-api/recipe/region-diet/region-diet | Agent discovery mode `region` |
| API_REFERENCE.md + saved Postman example | GET /recipe2-api/recipebyingredient/by-ingredients-categories-title | Agent discovery mode `include` |
| API_REFERENCE.md + saved Postman example | GET /recipe2-api/similar-recipes/{id} | Alternatives |

The RecipeDB and FlavorDB collections are now in `postman/`. `backend/tests/test_postman_contract.py`
replays their saved responses offline. New app endpoints: `/api/agents/*`, `/api/reports/*`,
`/api/targets/*`, `/api/bank/*`, `/api/demo/*` (migration `002_agents_reports.sql`).
