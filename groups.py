import uuid
import json
from aiohttp import web
from db import get_conn


async def list_groups(request: web.Request):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM groups").fetchall()
    conn.close()
    return web.json_response([dict(r) for r in rows])


async def create_group(request: web.Request):
    d = await request.json()
    gid = str(uuid.uuid4())
    conn = get_conn()
    conn.execute(
        "INSERT INTO groups VALUES(?,?,?,?,?,?)",
        (gid, d["subject"], d["classYear"], d["batch"], d["section"], request["userId"])
    )
    conn.commit()
    conn.close()
    return web.json_response({"id": gid}, status=201)


async def add_students(request: web.Request):
    gid = request.match_info["id"]
    d = await request.json()
    conn = get_conn()
    errors = []
    for cid in d.get("collegeIds", []):
        cid = cid.strip().upper()
        row = conn.execute("SELECT id FROM users WHERE collegeId=?", (cid,)).fetchone()
        if row:
            conn.execute("INSERT OR IGNORE INTO enrollments VALUES(?,?)", (gid, row["id"]))
        else:
            errors.append({"collegeId": cid, "error": "not found"})
    conn.commit()
    conn.close()
    return web.json_response({
        "added": len(d.get("collegeIds", [])) - len(errors),
        "errors": errors
    })
async def list_students(request: web.Request):
    gid = request.match_info["id"]
    conn = get_conn()
    rows = conn.execute(
        "SELECT u.id, u.collegeId, u.name, u.batch, u.section "
        "FROM users u "
        "JOIN enrollments e ON e.studentId = u.id "
        "WHERE e.groupId = ? AND u.role = 'student' "
        "ORDER BY u.collegeId",
        (gid,)
    ).fetchall()
    conn.close()
    return web.json_response([dict(r) for r in rows])
