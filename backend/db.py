from pathlib import Path
import json

import asyncpg

from .config import DATABASE_URL

async def initialize(conn):
    for kind in ("json", "jsonb"):
        await conn.set_type_codec(kind, schema="pg_catalog", encoder=json.dumps, decoder=json.loads)

async def connect():
    pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=5, init=initialize, timeout=5, command_timeout=12, statement_cache_size=0)
    try:
        async with pool.acquire() as conn, conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock(4271095)")
            await conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY)")
            for path in sorted(Path(__file__).with_name("migrations").glob("*.sql")):
                if not await conn.fetchval("SELECT 1 FROM schema_migrations WHERE name=$1", path.name):
                    await conn.execute(path.read_text())
                    await conn.execute("INSERT INTO schema_migrations VALUES ($1)", path.name)
    except BaseException:
        pool.terminate()
        raise
    return pool
