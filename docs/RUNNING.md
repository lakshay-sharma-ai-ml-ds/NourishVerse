# NourishVerse: running & configuration details

Intelligent nutrition for every stage of life. A local Fork-IT application
with MaternaAI and TinyBites workspaces and Foodoscope as its
sole external culinary data source.

## Run on your laptop

Requirements are Python 3.11 or 3.12 and PostgreSQL 17. The Compose file
starts PostgreSQL if you have Docker Desktop. Start Docker Desktop first.

```sh
cp .env.example .env
docker compose up -d --wait db
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

On Windows use `.venv\Scripts\activate`. Open
[http://127.0.0.1:8000](http://127.0.0.1:8000) and choose an experience.
If you already run PostgreSQL, configure `DATABASE_URL` with a local
database and a role that can run migrations. The application applies
versioned migrations on startup. Restart it after changing configuration.
Use one worker per key and stop the app before running the API smoke script
against the same cache.

## Configure Foodoscope

1. Join IIIT Delhi **Guest-N** on the event laptop. Follow the network
   instructions in the organizers’ Starter Guide.
2. Put the issued key in `.env` as `FOODOSCOPE_API_KEY=your_issued_key`.
   Paste the raw key without the Bearer prefix. The backend adds it.
3. Use the event HTTP gateway at `http://cosylab.iiitd.edu.in:6969`. To
   check reachability without spending tokens, open its documented
   `/recipe2-api/recipe/recipeofday` address and look for the JSON missing-key
   response.
4. From the project directory run `python -m scripts.check_foodoscope` to
   exercise the recipe of the day. Add `--all` for the six Starter Guide
   requests. Repeat an identical call to check the cache.
5. Only after the organizers have verified every team member as 18+, set
   `COCKTAILDB_TEAM_VERIFIED_18_PLUS=true` and restart. The research pantry
   search then appears in the workspace. Run the smoke script with
   `--cocktail` to also check the supplied collection’s myBar contract.

The guide describes a team key and the MCP guide describes a personal key.
Use the key arrangement the organizers issue. Keys may expire after the
event. The optional development MCP endpoint is
`http://cosylab.iiitd.edu.in:8765/mcp`, using the same Bearer header.
The application runs entirely on the REST contract.

| Environment variable | Purpose |
|---|---|
| `FOODOSCOPE_API_KEY` | Organizer-issued secret, server only |
| `FOODOSCOPE_BASE_URL` | Official HTTP gateway, port 6969 |
| `FOODOSCOPE_TIMEOUT` | Request timeout, 25 seconds by default, 20–30 supported |
| `FOODOSCOPE_CACHE_DIR` | Local JSON cache and per-key usage counter |
| `FOODOSCOPE_CACHE_TTL` | Freshness in seconds. Zero keeps successful responses indefinitely |
| `FOODOSCOPE_LOCAL_TOKEN_BUDGET` | Local successful-call ceiling, 100 by default. Shared use elsewhere can consume the upstream allocation |
| `COCKTAILDB_TEAM_VERIFIED_18_PLUS` | Organizer verification gate, disabled by default |
| `DATABASE_URL` | Private PostgreSQL connection string |
| `DATABASE_PASSWORD` | Password for the local Compose database. Match the value in DATABASE_URL |
| `PUBLIC_ORIGIN` | Browser origin for CSRF checking |
| `COOKIE_SECURE` | Require HTTPS cookies behind a TLS endpoint |

Cache files include successful payloads, timestamp, endpoint, source and
status. A fresh cache hit spends no token. A stale fallback is labeled with
the upstream failure. Failed requests do not populate response cache.
HTTP 429 enters a cooldown. The next manual action after the cooldown can
retry. App logs expose route templates and status categories. The local
budget is tracked independently of the upstream key balance.

## Workflows

Create one account and save a recovery code privately. Create one profile
per life stage under Profile & settings, or invite an existing caregiver
account explicitly. The invite is accepted within the app. The owner can
revoke access. Sign in through either experience with the same
account to access that workspace.

- Search RecipeDB by title, diet or calorie range. Search within the
  retrieved library by ingredient. Open a recipe for provenance,
  preparation, nutrition, safety findings and similar retrieved meals.
- Look up Foodoscope pairing evidence for an ingredient or search
  FlavorDB compounds by their descriptive profile.
- Add screened recipes to dated meal slots. The optimizer compares bounded
  combinations across selected profiles using a nutrition-coverage term,
  selected ingredient preferences, pantry gaps, shared ingredients and
  cooking burden. Purchase minimization is measured in item counts.
- Print weekly grocery lists for a profile or combine plans you own.
  Quantities are scaled by portions and combined for matching units.
  Unmeasured quantities remain visible.
- Record stage-appropriate observations. Profiles, caregiver permissions
  and logs are backed by PostgreSQL. Recipe and journal values remain
  traceable to their source.

## Verification

```sh
python -m unittest discover -s backend/tests -v
NV_TEST_DATABASE_URL=postgresql://... python -m unittest backend.tests.test_workflows -v
```

Use a disposable database for the integration test. Network responses in
the automated suite are isolated test fixtures. They are never seeded into
the running application. The authenticated campus smoke test is separate.

## Scope

Food safety checks are a conservative, deterministic subset of published
guidance. The rules await independent clinical review. RecipeDB ingredient
and preparation coverage governs meal eligibility. Packaged-food labels,
cross-contact, actual handling and final texture require human checking.
TinyBites limits automatic planning to the recorded feeding stage and a
small subset of previously tolerated smooth preparations.

The supplied collection confirms CocktailDB parsing. This project uses the
Starter Guide for RecipeDB and FlavorDB routes. Their organizer collections
and authenticated responses were unavailable at build time, so verify the
response adapters with the issued key. There is no bundled restaurant
pricing or external food composition dataset. Raw nutrition values with
unspecified bases are shown as reported. Per-serving totals use only
explicit data. Food pairing and ingredient overlap do not establish
culinary interchangeability.

Recipe alternatives are retrieved whole recipes. Automated ingredient-level
reconstruction, comprehensive clinical target coverage, and LLM-generated explanations are outside this build.
Explanations are deterministic and keep profile data local. The application
starts with empty accounts. Demo history is only added when a user clicks "Load demo journal" and is tagged so it can be cleared.

Run locally during the event. Use encrypted disk storage for sensitive
records. For a separate TLS deployment, set `COOKIE_SECURE=true`, set
`PUBLIC_ORIGIN` to the HTTPS origin, and configure TLS and restricted
database access. The event upstream itself uses organizer-required HTTP.
Backups, if taken by the operator, require separate retention and deletion
controls. The meal screening evidence is linked to the FDA and CDC pages in the app.

[Integration plan and endpoint inventory](docs/implementation.md).

## Two-experience edition

This source archive has MaternaAI and TinyBites. Start with a fresh
PostgreSQL database when running it for the first time. The archive
contains source, bundled design assets, migrations, tests and a secret-free
environment template. It contains no runtime database or API key.
