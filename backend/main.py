import asyncio
import base64
import binascii
from contextlib import asynccontextmanager
from datetime import date, timedelta
from decimal import Decimal
from functools import partial
import logging
import secrets
from uuid import UUID, uuid4

import asyncpg
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from . import db
from .auth import audit, create_session, digest, password_hash, throttle, verify
from .config import COOKIE_NAME, PUBLIC_ORIGIN, ROOT
from .engines import agents, demo
from .engines.flavor import analyze
from .engines.knowledge import INFANT_RECIPES, MATERNAL_RECIPES, infant_targets, maternal_targets as mother_targets
from .engines.nutrition import graph, maternal_reference
from .engines.planning import candidate_alternatives, groceries, ingredients, optimize
from .engines.safety import months_old, rulebook, validate
from .schemas import AgentAsk, Report, Cocktail, Credentials, Invite, Journal, Meal, Optimize, Profile, Recovery, Registration, Stage, VerifyPassword
from .services.culinary import compounds, metadata, norm, normalize_recipes
from .services.foodoscope_client import Foodoscope, FoodoscopeError

log = logging.getLogger("nourishverse")
FOOD = Foodoscope()
FRONT = ROOT / "frontend"

@asynccontextmanager
async def lifespan(app):
    try:
        app.state.pool = await db.connect()
    except (OSError, TimeoutError, asyncpg.PostgresError) as exc:
        app.state.pool = None
        log.warning("PostgreSQL startup failed (%s). Check the database connection and migrations.", type(exc).__name__)
    try:
        yield
    finally:
        if app.state.pool:
            try:
                await asyncio.wait_for(app.state.pool.close(), 3)
            except TimeoutError:
                app.state.pool.terminate()

app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

@app.middleware("http")
async def protections(request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        if request.headers.get("origin") != PUBLIC_ORIGIN:
            return JSONResponse({"detail": "Open the app at its configured origin."}, 403)
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            return JSONResponse({"detail": "Expected a JSON request."}, 415)
        length = request.headers.get("content-length", "")
        limit = 7_500_000 if request.url.path.startswith("/api/reports/") else 32768
        if not length.isdigit() or int(length) > limit:
            return JSONResponse({"detail": "Request is too large." if limit > 32768 else "Request must be at most 32 KB."}, 413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' https: data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response

@app.exception_handler(RequestValidationError)
async def invalid_request(_, exc):
    details = [{"field": ".".join(map(str, error["loc"][1:])), "message": error["msg"]} for error in exc.errors()]
    return JSONResponse({"detail": "Check the highlighted fields.", "fields": details}, 422)

@app.exception_handler(FoodoscopeError)
async def upstream_error(_, exc):
    return JSONResponse({"detail": str(exc), "code": exc.code}, exc.status)

@app.exception_handler(ValueError)
async def invalid_value(_, exc):
    return JSONResponse({"detail": str(exc)}, 400)

@app.exception_handler(asyncpg.PostgresError)
async def database_error(_, exc):
    log.warning("PostgreSQL error class: %s", type(exc).__name__)
    return JSONResponse({"detail": "The app database could not save or retrieve that record."}, 503)

async def connection(request: Request):
    pool = request.app.state.pool
    if pool is None:
        raise HTTPException(503, "Start PostgreSQL, then restart NourishVerse.")
    async with pool.acquire() as conn:
        yield conn

async def user(request: Request, conn=Depends(connection)):
    token = request.cookies.get(COOKIE_NAME, "")
    if not token or len(token) > 128:
        raise HTTPException(401, "Sign in to continue.")
    account = await conn.fetchrow("""SELECT u.id,u.email,u.name FROM users u
        JOIN user_sessions s ON u.id=s.user_id JOIN user_roles r ON u.id=r.user_id
        WHERE s.digest=$1 AND s.expires_at>now() AND r.role='member'""", digest(token))
    if not account:
        raise HTTPException(401, "Your session has expired. Sign in again.")
    return dict(account)

@app.get("/api/health")
async def health(request: Request):
    return {"database": request.app.state.pool is not None}

@app.get("/api/status")
async def status(account=Depends(user)):
    return FOOD.status()

@app.post("/api/{stage}/register")
async def register(stage: Stage, body: Registration, request: Request, response: Response, conn=Depends(connection)):
    throttle(request, "auth", 8)
    user_id = uuid4()
    hashed = await run_in_threadpool(password_hash, body.password)
    recovery = secrets.token_urlsafe(32)
    async with conn.transaction():
        inserted = await conn.fetchval("INSERT INTO users(id,email,name,password_hash,recovery_hash) VALUES($1,$2,$3,$4,$5) ON CONFLICT(email) DO NOTHING RETURNING id",
                                       user_id, body.email.casefold(), body.name, hashed, digest(recovery))
        if not inserted:
            raise HTTPException(409, "This email has an account. Sign in to continue.")
        await conn.execute("INSERT INTO user_roles VALUES($1,'member')", user_id)
        await conn.execute("INSERT INTO consents(user_id,version) VALUES($1,'2026-11-14')", user_id)
        await create_session(conn, user_id, response, request.cookies.get(COOKIE_NAME, ""))
        await audit(conn, user_id, "register")
    return {"recovery": recovery}

@app.post("/api/{stage}/login")
async def login(stage: Stage, body: Credentials, request: Request, response: Response, conn=Depends(connection)):
    throttle(request, "auth", 8)
    account = await conn.fetchrow("SELECT id,password_hash FROM users WHERE email=$1", body.email.casefold())
    if not await verify(body.password, account["password_hash"] if account else None):
        raise HTTPException(401, "Check your email and password.")
    async with conn.transaction():
        current = await conn.fetchval("SELECT password_hash FROM users WHERE id=$1 FOR UPDATE", account["id"])
        if current != account["password_hash"]:
            raise HTTPException(401, "Sign in with the current password.")
        await create_session(conn, account["id"], response, request.cookies.get(COOKIE_NAME, ""))
        await audit(conn, account["id"], "login")
    return {"ok": True}

@app.post("/api/{stage}/recover")
async def recovery(stage: Stage, body: Recovery, request: Request, conn=Depends(connection)):
    throttle(request, "auth", 8)
    new_password = await run_in_threadpool(password_hash, body.password)
    new_code = secrets.token_urlsafe(32)
    async with conn.transaction():
        account = await conn.fetchval("UPDATE users SET password_hash=$1,recovery_hash=$2 WHERE email=$3 AND recovery_hash=$4 RETURNING id",
                                      new_password, digest(new_code), body.email.casefold(), digest(body.recovery))
        if not account:
            raise HTTPException(401, "Check the email and recovery code.")
        await conn.execute("DELETE FROM user_sessions WHERE user_id=$1", account)
        await audit(conn, account, "recover")
    return {"recovery": new_code}

@app.post("/api/logout")
async def logout(request: Request, response: Response, conn=Depends(connection)):
    await conn.execute("DELETE FROM user_sessions WHERE digest=$1", digest(request.cookies.get(COOKIE_NAME, "")))
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}

@app.post("/api/account/delete")
async def delete_account(body: VerifyPassword, request: Request, response: Response, account=Depends(user), conn=Depends(connection)):
    throttle(request, "auth", 8)
    hashed = await conn.fetchval("SELECT password_hash FROM users WHERE id=$1", account["id"])
    if not await verify(body.password, hashed):
        raise HTTPException(403, "Enter the current password.")
    deleted = await conn.fetchval("DELETE FROM users WHERE id=$1 AND password_hash=$2 RETURNING id", account["id"], hashed)
    if not deleted:
        raise HTTPException(409, "Account changed. Sign in and retry.")
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}

PROFILE_QUERY = """SELECT p.*,m.trimester,
    i.birth_date,i.ready,i.complementary,i.feeding FROM profiles p
    LEFT JOIN maternal_profiles m ON p.id=m.profile_id
    LEFT JOIN infant_profiles i ON p.id=i.profile_id"""

async def profile_for(conn, account, stage, profile_id=None, action="view"):
    if profile_id is None:
        row = await conn.fetchrow(PROFILE_QUERY + " WHERE p.owner_id=$1 AND p.stage=$2", account["id"], stage)
    else:
        row = await conn.fetchrow(PROFILE_QUERY + " WHERE p.id=$1 AND p.stage IN ('materna','tinybites') AND ($2::text IS NULL OR p.stage=$2)", profile_id, stage)
    if not row:
        raise HTTPException(404, "Create or select a profile first.")
    result = dict(row)
    result["owned"] = result["owner_id"] == account["id"]
    if not result["owned"]:
        relationship = await conn.fetchrow("SELECT can_log,can_plan FROM caregiver_relationships WHERE profile_id=$1 AND caregiver_id=$2 AND accepted", result["id"], account["id"])
        if not relationship or action == "owner" or (action in {"can_log", "can_plan"} and not relationship[action]):
            raise HTTPException(403, "You need permission to access this profile.")
    result.pop("owner_id")
    result.update(result.pop("preferences"))
    for kind, target in (("allergy", "allergies"), ("restriction", "restrictions"), ("aversion", "aversions")):
        result[target] = [item["term"] for item in await conn.fetch("SELECT term FROM exclusions WHERE profile_id=$1 AND kind=$2 ORDER BY term", result["id"], kind)]
    return result

@app.get("/api/me")
async def me(account=Depends(user), conn=Depends(connection)):
    profiles = await conn.fetch("""SELECT p.id,p.name,p.stage,(p.owner_id=$1) AS owned
        FROM profiles p LEFT JOIN caregiver_relationships c ON c.profile_id=p.id AND c.caregiver_id=$1
        WHERE p.stage IN ('materna','tinybites') AND (p.owner_id=$1 OR c.accepted) ORDER BY p.stage,p.name""", account["id"])
    invitations = await conn.fetch("""SELECT p.id,p.name,p.stage,c.can_log,c.can_plan FROM caregiver_relationships c
        JOIN profiles p ON p.id=c.profile_id WHERE c.caregiver_id=$1 AND NOT c.accepted AND p.stage IN ('materna','tinybites')""", account["id"])
    return {**account, "profiles": [dict(p) for p in profiles], "invitations": [dict(p) for p in invitations]}

@app.get("/api/profiles/{stage}")
async def get_profile(stage: Stage, profile: UUID | None = None, account=Depends(user), conn=Depends(connection)):
    return await profile_for(conn, account, stage, profile)

@app.put("/api/profiles/{stage}")
async def put_profile(stage: Stage, body: Profile, account=Depends(user), conn=Depends(connection)):
    if stage == "materna" and body.mother_stage == "pregnant" and not body.trimester:
        raise HTTPException(422, "Select a pregnancy trimester.")
    if stage == "tinybites" and (not body.birth_date or not body.legal_caregiver or not 0 <= months_old(body.birth_date) < 24):
        raise HTTPException(422, "Confirm your caregiver role and enter a birth date less than 24 months ago.")
    extra = ("preferred", "sensory", "facilities", "mother_stage", "due_date", "baby_birth_date", "age", "height_cm",
             "pre_weight_kg", "current_weight_kg", "activity", "conditions", "supplements", "cuisine", "sex",
             "birth_weight_kg", "gestation_weeks", "texture_stage", "family_allergies", "pediatrician")
    prefs = {key: getattr(body, key) for key in extra}
    for key in ("due_date", "baby_birth_date"):
        prefs[key] = prefs[key].isoformat() if prefs[key] else None
    async with conn.transaction():
        pid = await conn.fetchval("""INSERT INTO profiles(id,owner_id,stage,name,diet,budget,minutes,preferences)
            VALUES($1,$2,$3,$4,$5,$6,$7,$8) ON CONFLICT(owner_id,stage)
            DO UPDATE SET name=excluded.name,diet=excluded.diet,budget=excluded.budget,minutes=excluded.minutes,
            preferences=excluded.preferences RETURNING id""", uuid4(), account["id"], stage, body.name, body.diet,
                                  Decimal(str(body.budget)) if body.budget is not None else None, body.minutes, prefs)
        if stage == "materna":
            await conn.execute("INSERT INTO maternal_profiles VALUES($1,$2) ON CONFLICT(profile_id) DO UPDATE SET trimester=excluded.trimester", pid, body.trimester or 3)
        else:
            await conn.execute("""INSERT INTO infant_profiles VALUES($1,$2,$3,$4,$5) ON CONFLICT(profile_id)
                DO UPDATE SET birth_date=excluded.birth_date,ready=excluded.ready,complementary=excluded.complementary,feeding=excluded.feeding""",
                               pid, body.birth_date, body.ready, body.complementary, body.feeding)
        await conn.execute("DELETE FROM exclusions WHERE profile_id=$1", pid)
        terms = [(pid, kind, term) for kind, group in (("allergy", body.allergies), ("restriction", body.restrictions), ("aversion", body.aversions)) for term in group]
        await conn.executemany("INSERT INTO exclusions VALUES($1,$2,$3)", terms)
        await audit(conn, account["id"], "profile_consent_and_save")
    return await profile_for(conn, account, stage, pid)

@app.delete("/api/profiles/{stage}")
async def withdraw_profile(stage: Stage, account=Depends(user), conn=Depends(connection)):
    async with conn.transaction():
        await conn.execute("DELETE FROM profiles WHERE owner_id=$1 AND stage=$2", account["id"], stage)
        await audit(conn, account["id"], "withdraw_profile_consent")
    return {"ok": True}

@app.get("/api/care/{pid}")
async def care(pid: UUID, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid, "owner")
    rows = await conn.fetch("""SELECT c.caregiver_id,u.name,c.can_log,c.can_plan,c.accepted
        FROM caregiver_relationships c JOIN users u ON u.id=c.caregiver_id WHERE c.profile_id=$1""", pid)
    return [dict(row) for row in rows]

@app.post("/api/care/{pid}")
async def invite(pid: UUID, body: Invite, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid, "owner")
    person = await conn.fetchval("SELECT id FROM users WHERE email=$1", body.email.casefold())
    if not person or person == account["id"]:
        raise HTTPException(400, "Use the email of a different registered account.")
    async with conn.transaction():
        await conn.execute("""INSERT INTO caregiver_relationships(profile_id,caregiver_id,can_log,can_plan) VALUES($1,$2,$3,$4)
            ON CONFLICT(profile_id,caregiver_id) DO UPDATE SET can_log=excluded.can_log,can_plan=excluded.can_plan,accepted=false""",
                           pid, person, body.can_log, body.can_plan)
        await audit(conn, account["id"], "invite_caregiver")
    return {"ok": True}

@app.post("/api/care/{pid}/accept")
async def accept(pid: UUID, account=Depends(user), conn=Depends(connection)):
    changed = await conn.fetchval("UPDATE caregiver_relationships SET accepted=true WHERE profile_id=$1 AND caregiver_id=$2 RETURNING profile_id", pid, account["id"])
    if not changed:
        raise HTTPException(404, "The invitation is unavailable.")
    return {"ok": True}

@app.delete("/api/care/{pid}/{person}")
async def revoke(pid: UUID, person: UUID, account=Depends(user), conn=Depends(connection)):
    if person != account["id"]:
        await profile_for(conn, account, None, pid, "owner")
    await conn.execute("DELETE FROM caregiver_relationships WHERE profile_id=$1 AND caregiver_id=$2", pid, person)
    return {"ok": True}

async def screen(conn, profile, recipes):
    reactions, introduced = set(), set()
    if profile["stage"] == "tinybites":
        for row in await conn.fetch("SELECT details FROM journal_entries WHERE profile_id=$1 AND kind='introduction'", profile["id"]):
            entry = row["details"]
            if entry["outcome"] in {"Reaction", "Uncertain"}:
                reactions.add(entry["item"])
            if entry["outcome"] == "Tolerated":
                introduced.add(entry["item"])
    return [{**recipe, "safety": validate(recipe, profile, reactions=reactions, introduced=introduced - reactions)} for recipe in recipes]

@app.get("/api/recipes/{pid}")
async def search(pid: UUID, request: Request, mode: str = "daily", q: str = Query("", max_length=100),
                 page: int = Query(1, ge=1, le=100), low: int = 200, high: int = 500,
                 account=Depends(user), conn=Depends(connection)):
    throttle(request, "food", 20)
    profile = await profile_for(conn, account, None, pid)
    record = await run_in_threadpool(partial(FOOD.search, mode, query=q, page=page, low=low, high=high,
                                             diet=profile.get("diet") if profile.get("diet") in {"vegan", "vegetarian"} else "vegetarian"))
    recipes = normalize_recipes(record)
    if mode == "diet" and q.strip().casefold() in {"vegan", "vegetarian"}:
        for recipe in recipes:
            if not recipe["diet"]:
                recipe["diet"] = q.strip().casefold()
    async with conn.transaction():
        for item in recipes:
            await conn.execute("""INSERT INTO recipe_records(id,title,document) VALUES($1,$2,$3)
                ON CONFLICT(id) DO UPDATE SET title=excluded.title, document=excluded.document, refreshed_at=now()
                WHERE (excluded.document->'provenance'->>'fetchedAt') >= (recipe_records.document->'provenance'->>'fetchedAt')
                  AND ((excluded.document->>'ingredientsStructured')::boolean OR NOT (recipe_records.document->>'ingredientsStructured')::boolean)""",
                               item["id"], item["title"], item)
    return {"recipes": await screen(conn, profile, recipes), "provenance": metadata(record), "page": page}

async def read_recipe(conn, rid):
    value = await conn.fetchval("SELECT document FROM recipe_records WHERE id=$1", rid)
    if not value:
        raise HTTPException(404, "Search RecipeDB to retrieve this recipe first.")
    return value

@app.get("/api/library/{pid}")
async def library(pid: UUID, ingredient: str = Query("", max_length=100), saved: bool = False,
                  account=Depends(user), conn=Depends(connection)):
    profile = await profile_for(conn, account, None, pid)
    rows = await conn.fetch("""SELECT r.document FROM recipe_records r LEFT JOIN saved_recipes s
        ON r.id=s.recipe_id AND s.profile_id=$1 WHERE (NOT $2 OR s.recipe_id IS NOT NULL)
        ORDER BY r.refreshed_at DESC LIMIT 100""", pid, saved)
    key = norm(ingredient)
    recipes = [row["document"] for row in rows if not key or any(key in term for term in ingredients(row["document"]))]
    return await screen(conn, profile, recipes)

async def complete(conn, document):
    """Listing routes omit ingredients and steps; fetch /search-recipe/:id once (cached) to fill them."""
    if document.get("ingredientsStructured") and document.get("steps"):
        return document
    try:
        record = await run_in_threadpool(FOOD.details, document["id"])
        full = next((r for r in normalize_recipes(record) if r["id"] == document["id"]), None)
    except (FoodoscopeError, ValueError):
        return document
    if not full:
        return document
    merged = {**document, **{k: v for k, v in full.items() if v not in (None, "", [], {})},
              "nutrition": {**document.get("nutrition", {}), **full.get("nutrition", {})}}
    await conn.execute("UPDATE recipe_records SET document=$2, refreshed_at=now() WHERE id=$1", document["id"], merged)
    return merged

@app.get("/api/recipe/{pid}/{rid}")
async def details(pid: UUID, rid: str, account=Depends(user), conn=Depends(connection)):
    profile = await profile_for(conn, account, None, pid)
    recipe = (await screen(conn, profile, [await complete(conn, await read_recipe(conn, rid))]))[0]
    rows = await conn.fetch("SELECT document FROM recipe_records ORDER BY refreshed_at DESC LIMIT 100")
    alternatives = candidate_alternatives(recipe, await screen(conn, profile, [r["document"] for r in rows]))
    saved = await conn.fetchval("SELECT true FROM saved_recipes WHERE profile_id=$1 AND recipe_id=$2", pid, rid)
    return {**recipe, "alternatives": alternatives, "saved": bool(saved), "knowledgeGraph": graph(recipe)}

@app.get("/api/recipe/{pid}/{rid}/flavor")
async def recipe_flavor(pid: UUID, rid: str, request: Request, alias: str = Query(min_length=1, max_length=100),
                        account=Depends(user), conn=Depends(connection)):
    throttle(request, "food", 20)
    profile = await profile_for(conn, account, None, pid)
    recipe = await read_recipe(conn, rid)
    if not any(norm(value.get("alias") or value["name"]) == norm(alias) for value in recipe["ingredients"]):
        raise HTTPException(422, "Choose an ingredient in this Foodoscope recipe.")
    return await run_in_threadpool(analyze, recipe, profile["sensory"], alias, FOOD)

@app.get("/api/references/maternal")
async def maternal_targets(account=Depends(user)):
    return maternal_reference()

@app.put("/api/recipe/{pid}/{rid}/favorite")
async def save_recipe(pid: UUID, rid: str, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid, "owner")
    await read_recipe(conn, rid)
    await conn.execute("INSERT INTO saved_recipes VALUES($1,$2) ON CONFLICT DO NOTHING", pid, rid)
    return {"ok": True}

@app.delete("/api/recipe/{pid}/{rid}/favorite")
async def unsave_recipe(pid: UUID, rid: str, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid, "owner")
    await conn.execute("DELETE FROM saved_recipes WHERE profile_id=$1 AND recipe_id=$2", pid, rid)
    return {"ok": True}

@app.get("/api/flavor")
async def flavor(request: Request, mode: str, q: str = Query(min_length=1, max_length=100), page: int = Query(0, ge=0, le=99), account=Depends(user)):
    throttle(request, "food", 20)
    if not q.strip() or mode not in {"pair", "molecules"}:
        raise HTTPException(422, "Choose a flavor search and enter a term.")
    record = await run_in_threadpool(FOOD.pair, q) if mode == "pair" else await run_in_threadpool(FOOD.molecules, q, page)
    return {"data": record["data"], "compounds": compounds(record) if mode == "molecules" else [], "provenance": metadata(record)}

@app.post("/api/cocktails")
async def cocktails(body: Cocktail, request: Request, account=Depends(user)):
    throttle(request, "food", 20)
    record = await run_in_threadpool(FOOD.my_bar, body.ingredients, body.page)
    payload = record["data"].get("payload") if isinstance(record["data"], dict) else None
    if not isinstance(payload, list):
        raise FoodoscopeError("schema", "CocktailDB returned an unsupported myBar response.", 502)
    return {"results": payload, "provenance": metadata(record), "page": body.page,
            "total": record["data"].get("total_count")}

@app.get("/api/rules")
async def rules():
    return rulebook()

@app.get("/api/plan/{pid}")
async def get_plan(pid: UUID, week: date, account=Depends(user), conn=Depends(connection)):
    profile = await profile_for(conn, account, None, pid)
    rows = await conn.fetch("""SELECT m.id,m.day,m.meal,m.portions,r.document FROM meal_plan_items m
        JOIN recipe_records r ON r.id=m.recipe_id WHERE m.profile_id=$1 AND m.day BETWEEN $2 AND $3 ORDER BY m.day,m.meal""",
                            pid, week, week + timedelta(days=6))
    screened = await screen(conn, profile, [row["document"] for row in rows])
    return [{"id": row["id"], "day": row["day"], "meal": row["meal"], "portions": row["portions"], "recipe": recipe}
            for row, recipe in zip(rows, screened)]

@app.post("/api/plan/{pid}")
async def add_meal(pid: UUID, body: Meal, account=Depends(user), conn=Depends(connection)):
    async with conn.transaction():
        profile = await profile_for(conn, account, None, pid, "can_plan")
        recipe = await read_recipe(conn, body.recipe)
        outcome = (await screen(conn, profile, [recipe]))[0]["safety"]
        if outcome["state"] != "PASS":
            raise HTTPException(422, "Only recipes that pass the current screening can be planned.")
        await conn.execute("""INSERT INTO meal_plan_items VALUES($1,$2,$3,$4,$5,$6)
            ON CONFLICT(profile_id,day,meal,recipe_id) DO UPDATE SET portions=excluded.portions""", uuid4(),
                           pid, body.recipe, body.day, body.meal, Decimal(str(body.portions)))
    return {"ok": True}

@app.delete("/api/plan/{pid}/{item}")
async def remove_meal(pid: UUID, item: UUID, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid, "can_plan")
    await conn.execute("DELETE FROM meal_plan_items WHERE id=$1 AND profile_id=$2", item, pid)
    return {"ok": True}

@app.post("/api/optimize")
async def select_meals(body: Optimize, account=Depends(user), conn=Depends(connection)):
    if len(set(body.profiles)) != len(body.profiles):
        raise HTTPException(422, "Select each profile once.")
    profiles = [await profile_for(conn, account, None, p) for p in body.profiles]
    results = await conn.fetch("SELECT document FROM recipe_records ORDER BY refreshed_at DESC LIMIT 100")
    recipes = [row["document"] for row in results]
    candidates = [await screen(conn, profile, recipes) for profile in profiles]
    options = optimize(candidates, [set(p.get("preferred", [])) for p in profiles], {norm(item) for item in body.pantry})
    return {"solutions": options, "profiles": [{"id": p["id"], "name": p["name"]} for p in profiles],
            "coverage": [{"pass": sum(r["safety"]["state"] == "PASS" for r in group), "total": len(group)} for group in candidates]}

@app.get("/api/grocery/{pid}")
async def get_grocery(pid: UUID, week: date, household: bool = False, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid)
    profiles = [pid]
    if household:
        own = await conn.fetch("SELECT id FROM profiles WHERE owner_id=$1 AND stage IN ('materna','tinybites')", account["id"])
        profiles = list(dict.fromkeys([pid, *(row["id"] for row in own)]))
    plans = [await get_plan(p, week, account, conn) for p in profiles]
    valid = [item for group in plans for item in group if item["recipe"]["safety"]["state"] == "PASS"]
    checks = {r["item"] for r in await conn.fetch("SELECT item FROM grocery_checks WHERE user_id=$1 AND week=$2", account["id"], week)}
    return {"items": [{**item, "checked": item["key"] in checks} for item in groceries(valid)],
            "onHold": sum(map(len, plans)) - len(valid), "meals": len(valid)}

@app.put("/api/grocery/check")
async def grocery_check(week: date, item: str = Query(min_length=1, max_length=500), checked: bool = True,
                        account=Depends(user), conn=Depends(connection)):
    if checked:
        await conn.execute("INSERT INTO grocery_checks VALUES($1,$2,$3) ON CONFLICT DO NOTHING", account["id"], week, item)
    else:
        await conn.execute("DELETE FROM grocery_checks WHERE user_id=$1 AND week=$2 AND item=$3", account["id"], week, item)
    return {"ok": True}

@app.get("/api/journal/{pid}")
async def get_journal(pid: UUID, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid)
    rows = await conn.fetch("SELECT id,kind,day,details FROM journal_entries WHERE profile_id=$1 ORDER BY day DESC,id LIMIT 250", pid)
    return [dict(row) for row in rows]

@app.post("/api/journal/{pid}")
async def add_journal(pid: UUID, body: Journal, account=Depends(user), conn=Depends(connection)):
    profile = await profile_for(conn, account, None, pid, "can_log")
    if body.kind in {"growth", "introduction"} and profile["stage"] != "tinybites" or body.kind == "wellbeing" and profile["stage"] != "materna":
        raise HTTPException(422, "Choose an entry supported by this experience.")
    if body.kind in {"meal", "water", "vitals"} and profile["stage"] == "tinybites" and body.kind != "meal":
        raise HTTPException(422, "Choose an entry supported by this experience.")
    values = body.model_dump(mode="json")
    if body.kind == "meal" and body.recipe_key:
        bank = MATERNAL_RECIPES if profile["stage"] == "materna" else INFANT_RECIPES
        recipe = bank.get(body.recipe_key)
        if recipe and not body.metrics:
            portions = body.value or 1
            values["metrics"] = {k: round(recipe[k] * portions, 2) for k in demo.NUTRI if k in recipe}
    if body.kind == "intake":
        value = await read_recipe(conn, body.recipe_id)
        values["nutrition"] = value["nutrition"]
        values["recipeName"] = value["title"]
    await conn.execute("INSERT INTO journal_entries VALUES($1,$2,$3,$4,$5,$6)",
                       uuid4(), pid, account["id"], body.kind, body.day, values)
    return {"ok": True}

@app.delete("/api/journal/{pid}/{entry}")
async def remove_journal(pid: UUID, entry: UUID, account=Depends(user), conn=Depends(connection)):
    profile = await profile_for(conn, account, None, pid, "can_log")
    await conn.execute("DELETE FROM journal_entries WHERE id=$1 AND profile_id=$2 AND ($3 OR author_id=$4)", entry, pid, profile["owned"], account["id"])
    return {"ok": True}

# ---------------------------------------------------------------------------
# Targets, agents, medical reports and demo data
# ---------------------------------------------------------------------------
@app.get("/api/targets/{pid}")
async def targets(pid: UUID, account=Depends(user), conn=Depends(connection)):
    profile = await profile_for(conn, account, None, pid)
    if profile["stage"] == "materna":
        return {"targets": mother_targets(profile), "basis": "ICMR-NIN 2020 RDA (Indian reference woman, moderate activity)"}
    age = agents.months_between(profile["birth_date"])
    return {"targets": infant_targets(age), "age": age, "basis": "WHO 2023 complementary-feeding energy + reference intakes, 6–23 months"}

@app.get("/api/bank/{stage}")
async def bank(stage: Stage, account=Depends(user)):
    data = MATERNAL_RECIPES if stage == "materna" else INFANT_RECIPES
    return [{"key": k, "name": v["name"], "meal": v.get("meal", ""), "age": v.get("age"), "kcal": v["kcal"]} for k, v in data.items()]

@app.get("/api/agents/{stage}/{kind}")
async def agent_presets(stage: Stage, kind: str, account=Depends(user)):
    if kind not in {"optimizer", "helper"}:
        raise HTTPException(404, "Unknown agent.")
    return agents.presets(stage, kind)

async def reports_for(conn, pid):
    rows = await conn.fetch("""SELECT id,report_date,kind,title,details,notes,image_mime IS NOT NULL AS has_image,image_mime,created_at
        FROM medical_reports WHERE profile_id=$1 ORDER BY report_date DESC, created_at DESC""", pid)
    return [{**dict(r), "report_date": r["report_date"].isoformat()} for r in rows]

@app.post("/api/agents/{pid}/{kind}")
async def ask_agent(pid: UUID, kind: str, body: AgentAsk, request: Request, account=Depends(user), conn=Depends(connection)):
    if kind not in {"optimizer", "helper"}:
        raise HTTPException(404, "Unknown agent.")
    throttle(request, "agent", 40)
    profile = await profile_for(conn, account, None, pid)
    reports = await reports_for(conn, pid)
    summary = {}
    journal = await conn.fetch("SELECT kind,day,details FROM journal_entries WHERE profile_id=$1 ORDER BY day", pid)
    summary["weights"] = [{"day": r["day"].isoformat(), "value": r["details"]["value"]} for r in journal
                          if r["kind"] == "growth" and r["details"].get("unit") == "kg"]
    profile["reactions"] = [r["details"]["item"] for r in journal if r["kind"] == "introduction" and r["details"].get("outcome") == "Reaction"]
    answer = await run_in_threadpool(agents.run, profile["stage"], kind, body.prompt, profile, reports, body.preset or None, summary)
    await conn.execute("INSERT INTO agent_runs VALUES($1,$2,$3,$4,$5)", uuid4(), pid, kind, body.prompt, answer.get("scenario"))
    return answer

@app.get("/api/agents-log/{pid}")
async def agent_log(pid: UUID, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid)
    rows = await conn.fetch("SELECT agent,prompt,scenario,created_at FROM agent_runs WHERE profile_id=$1 ORDER BY created_at DESC LIMIT 20", pid)
    return [dict(r) for r in rows]

@app.get("/api/reports/{pid}")
async def list_reports(pid: UUID, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid)
    return await reports_for(conn, pid)

IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp", "application/pdf"}

@app.post("/api/reports/{pid}")
async def add_report(pid: UUID, body: Report, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid, "can_log")
    mime, blob = None, None
    if body.image:
        header, _, data = body.image.partition(",")
        mime = header.removeprefix("data:").removesuffix(";base64")
        if mime not in IMAGE_TYPES or not header.endswith(";base64"):
            raise HTTPException(422, "Upload a PNG, JPEG, WebP or PDF file.")
        try:
            blob = base64.b64decode(data, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(422, "The file could not be read.") from None
        if len(blob) > 5_000_000:
            raise HTTPException(413, "Keep report files under 5 MB.")
    rid = uuid4()
    await conn.execute("""INSERT INTO medical_reports(id,profile_id,author_id,report_date,kind,title,details,notes,image_mime,image)
        VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)""", rid, pid, account["id"], body.report_date, body.kind, body.title,
                       body.details, body.notes, mime, blob)
    await audit(conn, account["id"], "add_medical_report")
    return {"id": str(rid)}

@app.get("/api/reports/{pid}/{rid}/file")
async def report_file(pid: UUID, rid: UUID, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid)
    row = await conn.fetchrow("SELECT image_mime,image FROM medical_reports WHERE id=$1 AND profile_id=$2", rid, pid)
    if not row or not row["image"]:
        raise HTTPException(404, "No file attached.")
    return Response(row["image"], media_type=row["image_mime"], headers={"Cache-Control": "private, max-age=600"})

@app.delete("/api/reports/{pid}/{rid}")
async def delete_report(pid: UUID, rid: UUID, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid, "can_log")
    await conn.execute("DELETE FROM medical_reports WHERE id=$1 AND profile_id=$2", rid, pid)
    return {"ok": True}

@app.post("/api/demo/{pid}")
async def seed_demo(pid: UUID, account=Depends(user), conn=Depends(connection)):
    profile = await profile_for(conn, account, None, pid, "owner")
    rows = demo.maternal(profile) if profile["stage"] == "materna" else demo.infant(profile)
    async with conn.transaction():
        await conn.execute("DELETE FROM journal_entries WHERE profile_id=$1 AND (details->>'demo')::boolean", pid)
        await conn.execute("DELETE FROM medical_reports WHERE profile_id=$1 AND title = ANY($2::text[])", pid,
                           [r["title"] for r in demo.reports(profile["stage"])])
        await conn.executemany("INSERT INTO journal_entries VALUES($1,$2,$3,$4,$5,$6)",
                               [(uuid4(), pid, account["id"], r["kind"], r["day"], {k: v for k, v in r.items() if k not in ("kind", "day")}) for r in rows])
        for r in demo.reports(profile["stage"]):
            await conn.execute("""INSERT INTO medical_reports(id,profile_id,author_id,report_date,kind,title,details,notes)
                VALUES($1,$2,$3,$4,$5,$6,$7,$8)""", uuid4(), pid, account["id"], r["report_date"], r["kind"], r["title"], r["details"], r["notes"])
    return {"entries": len(rows)}

@app.delete("/api/demo/{pid}")
async def clear_demo(pid: UUID, account=Depends(user), conn=Depends(connection)):
    await profile_for(conn, account, None, pid, "owner")
    await conn.execute("DELETE FROM journal_entries WHERE profile_id=$1 AND (details->>'demo')::boolean", pid)
    return {"ok": True}

app.mount("/assets", StaticFiles(directory=FRONT / "assets"), name="assets")

@app.get("/")
@app.get("/{stage}")
@app.get("/{stage}/{screen_name}")
async def ui(stage: Stage | None = None, screen_name: str = ""):
    return FileResponse(FRONT / "index.html")
