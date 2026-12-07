import uuid
import json
from aiohttp import web
from db import get_conn, _verify

_tokens: dict = {}


async def login(request: web.Request):
    data = await request.json()
    conn = get_conn()
    row = None
    if data.get("email"):
        row = conn.execute(
            "SELECT * FROM users WHERE email=? AND role='professor'",
            (data["email"],)
        ).fetchone()
    elif data.get("collegeId"):
        cid = data["collegeId"].strip().upper()
        row = conn.execute(
            "SELECT * FROM users WHERE collegeId=? AND role='student'",
            (cid,)
        ).fetchone()
    conn.close()
    if not row or not _verify(data.get("password", ""), row["passwordHash"]):
        raise web.HTTPUnauthorized(text=json.dumps({"error": "bad credentials"}))
    token = str(uuid.uuid4())
    _tokens[token] = row["id"]
    return web.json_response({
        "token": token,
        "userId": row["id"],
        "role": row["role"],
        "name": row["name"]
    })


@web.middleware
async def auth_middleware(request, handler):
    if request.path in ("/auth/login", "/health"):
        return await handler(request)
    tok = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    uid = _tokens.get(tok)
    if not uid:
        raise web.HTTPUnauthorized(text=json.dumps({"error": "invalid token"}))
    conn = get_conn()
    row = conn.execute("SELECT role FROM users WHERE id=?", (uid,)).fetchone()
    conn.close()
    request["userId"] = uid
    request["role"] = row["role"] if row else "student"
    return await handler(request)
