from collections import defaultdict, deque
import hashlib
import hmac
import secrets
import time
from uuid import uuid4

from fastapi import HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool

from .config import COOKIE_NAME, COOKIE_SECURE, SESSION_AGE

tries = defaultdict(deque)
def throttle(request: Request, bucket, maximum, window=60):
    now = time.monotonic()
    if len(tries) > 512:
        for key, history in list(tries.items()):
            if not history or history[-1] < now - 900:
                del tries[key]
    history = tries[(request.client.host if request.client else "local", bucket)]
    while history and history[0] < now - window:
        history.popleft()
    if len(history) >= maximum:
        raise HTTPException(429, "Too many attempts. Wait before retrying.")
    history.append(now)

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def password_hash(value, salt=None):
    salt = salt or secrets.token_hex(16)
    value_bytes = hashlib.scrypt(value.encode(), salt=bytes.fromhex(salt), n=32768, r=8, p=1, maxmem=64*1024*1024)
    return f"{salt}:{value_bytes.hex()}"

async def verify(value, stored):
    salt = stored.split(":", 1)[0] if stored else "0"*32
    computed = await run_in_threadpool(password_hash, value, salt)
    return hmac.compare_digest(computed, stored or "invalid")

async def create_session(conn, user_id, response: Response, existing=""):
    token = secrets.token_urlsafe(32)
    if existing:
        await conn.execute("DELETE FROM user_sessions WHERE digest=$1", digest(existing))
    await conn.execute("DELETE FROM user_sessions WHERE expires_at<=now()")
    await conn.execute("INSERT INTO user_sessions VALUES($1,$2,now()+make_interval(secs=>$3))",
                       digest(token), user_id, float(SESSION_AGE))
    response.set_cookie(COOKIE_NAME, token, max_age=SESSION_AGE, httponly=True, secure=COOKIE_SECURE, samesite="strict", path="/")

async def audit(conn, user_id, action):
    await conn.execute("INSERT INTO audit_logs(user_id,action) VALUES($1,$2)", user_id, action)
