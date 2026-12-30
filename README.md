# NourishVerse

> Built this at Fork-IT 2026 (ESYA'26, IIIT-Delhi). Two AI dashboards that help new/expecting moms and babies eat right, by actually reading your lab reports and asking plain questions instead of giving generic diet advice.

| | |
|---|---|
| **Team** | `t57` · Resiliants |
| **APIs used** | ☑ RecipeDB · ☑ FlavorDB · ☐ CocktailDB (locked behind an 18+ check) |

## Why we made this
A lot of Indian moms get conflicting food advice right when they need it most: anaemia, gestational diabetes, and then the stress of introducing a baby's first foods. Most recipe apps don't care about your trimester, your lab values, your allergies or your baby's age. And doctors genuinely don't have time to explain all this in a 5 minute visit. So we tried to build the thing that would explain it.

## What it actually does
It's one account, two workspaces:

- **MaternaAI**: for pregnancy, breastfeeding and postpartum. Tracks your nutrients against ICMR-NIN targets, and has a **Recipe Optimizer Agent** that reads your profile and your uploaded lab reports (Hb, ferritin, OGTT, TSH) to figure out what you can safely eat and why. There's also an **Ask Materna** agent for quick questions, and a printable report for your doctor.
- **TinyBites**: same idea but for feeding babies 0 to 24 months. WHO feeding diversity tracking, an allergen tracker, growth charts, and an age aware **Tiny Recipe Agent**.
- Flip on **Demo mode** and it fills in 14 days of realistic journal and lab data so you can try everything without typing it all in yourself.

![screenshot](docs/images/screenshot.png)

## How it's wired up

```mermaid
flowchart TD
    U["Browser<br/>(plain JS, SVG charts, no build step)"]
    API["FastAPI backend"]
    DB[("PostgreSQL<br/>profiles, journal, reports")]
    AG["agents.py<br/>plan then screen then rank then explain"]
    KN["knowledge.py<br/>ICMR-NIN / WHO targets"]
    SF["safety.py<br/>pregnancy and infant rules"]
    FC["foodoscope_client.py<br/>(cached and rate limit aware)"]
    FS[("FoodoScope Gateway<br/>RecipeDB 2, FlavorDB")]

    U -->|JSON, same origin, CSRF and CSP| API
    API --> DB
    API --> AG
    AG --> KN
    AG --> SF
    API --> FC
    FC --> FS
```

Basically: the browser never talks to FoodoScope directly, the API key stays on the backend, every response gets cached so we don't burn calls, and the "agent" is really a deterministic pipeline (plan, screen for safety, rank, explain) rather than a black box. We wanted it explainable, not magic. We even replay the organisers' own Postman examples offline as a test (`backend/tests/test_postman_contract.py`) to make sure our parsing doesn't silently break.

## Running it yourself

```bash
git clone https://github.com/Fork-IT-2026-Esya/forkit26-t57-resiliants && cd forkit26-t57-resiliants
cp .env.example .env                 # drop in your FOODOSCOPE_API_KEY
docker compose up -d --wait db
pip install -r requirements.txt
python3 -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
# then open http://127.0.0.1:8000, make an account, and hit "Load demo journal"
```

Run the test suite with `python -m unittest discover -s backend/tests`. More detail in [`docs/RUNNING.md`](docs/RUNNING.md) if something doesn't work.

## If we had more time
An LLM layer on top (keeping the safety rules as a hard guardrail, not optional), OCR so you don't have to manually type lab values, getting an actual clinician to review our rule set, a Hindi UI, and auto generated weekly meal plans.

## Credits
Recipe and flavour data from [FoodoScope](https://cosylab.iiitd.edu.in) (RecipeDB, FlavorDB, CocktailDB), Complex Systems Lab, IIIT-Delhi. Nutrition targets from ICMR-NIN 2020/2024, WHO 2023, IOM 2009, CDC/NHS/IAP. Built on FastAPI, PostgreSQL and Lucide icons. We used Claude (Anthropic) to help write and refactor code and draft agent content; everything was reviewed by us before shipping. This is a hackathon project, not medical advice.
