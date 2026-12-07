import uuid
from aiohttp import web
from db import get_conn


async def create_topic(request: web.Request):
    d = await request.json()
    tid = str(uuid.uuid4())
    conn = get_conn()
    conn.execute(
        "INSERT INTO topics VALUES(?,?,?,?,?,NULL)",
        (tid, d["groupId"], d["title"], d.get("description", ""), "pending")
    )
    conn.commit()
    conn.close()
    return web.json_response({"id": tid}, status=201)


async def patch_topic(request: web.Request):
    tid = request.match_info["id"]
    d = await request.json()
    conn = get_conn()
    for col in ("title", "description", "status", "taughtOn"):
        if col in d:
            conn.execute(f"UPDATE topics SET {col}=? WHERE id=?", (d[col], tid))
    conn.commit()
    conn.close()
    return web.json_response({"ok": True})


async def delete_topic(request: web.Request):
    if request.get("role") != "professor":
        return web.json_response({"ok": False, "message": "Professor only"}, status=403)
    tid = request.match_info["id"]
    conn = get_conn()
    row = conn.execute("SELECT id FROM topics WHERE id=?", (tid,)).fetchone()
    if not row:
        conn.close()
        return web.json_response({"ok": False, "message": "Topic not found"}, status=404)
    conn.execute("DELETE FROM subtopics WHERE topicId=?", (tid,))
    conn.execute("DELETE FROM topics WHERE id=?", (tid,))
    conn.commit()
    conn.close()
    return web.json_response({"ok": True, "message": "Topic deleted successfully"})


async def add_subtopics(request: web.Request):
    tid = request.match_info["id"]
    d = await request.json()
    conn = get_conn()
    topic = conn.execute("SELECT id FROM topics WHERE id=?", (tid,)).fetchone()
    if not topic:
        conn.close()
        return web.json_response({"ok": False, "message": "Topic not found"}, status=404)
    existing = {r["title"] for r in conn.execute(
        "SELECT title FROM subtopics WHERE topicId=?", (tid,)).fetchall()}
    saved = 0
    for s in d.get("subtitles", []):
        if s not in existing:
            conn.execute("INSERT INTO subtopics VALUES(?,?,?,0)", (str(uuid.uuid4()), tid, s))
            existing.add(s)
            saved += 1
    conn.commit()
    conn.close()
    return web.json_response({"ok": True, "savedCount": saved, "message": "Subtopics saved successfully"})


async def list_topics(request: web.Request):
    gid = request.query.get("groupId")
    conn = get_conn()
    if gid:
        rows = conn.execute("SELECT * FROM topics WHERE groupId=? ORDER BY rowid", (gid,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM topics ORDER BY rowid").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        subs = conn.execute(
            "SELECT title FROM subtopics WHERE topicId=? ORDER BY rowid", (d["id"],)
        ).fetchall()
        d["subtitles"] = [s["title"] for s in subs]
        out.append(d)
    conn.close()
    return web.json_response(out)


async def group_topics(request: web.Request):
    gid = request.match_info["groupId"]
    conn = get_conn()
    rows = conn.execute("SELECT * FROM topics WHERE groupId=? ORDER BY rowid", (gid,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        subs = conn.execute(
            "SELECT title FROM subtopics WHERE topicId=? ORDER BY rowid", (d["id"],)
        ).fetchall()
        d["subtitles"] = [s["title"] for s in subs]
        out.append(d)
    conn.close()
    return web.json_response(out)
