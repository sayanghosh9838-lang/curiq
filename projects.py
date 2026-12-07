import uuid
from aiohttp import web
from db import get_conn


async def create_project(request: web.Request):
    d = await request.json()
    pid = str(uuid.uuid4())
    conn = get_conn()
    conn.execute(
        "INSERT INTO projects VALUES(?,?,?,?,?)",
        (pid, d["groupId"], d["title"], d["description"], d["domain"])
    )
    members = []
    errors = []
    for cid in d.get("memberCollegeIds", []):
        cid = cid.strip().upper()
        row = conn.execute(
            "SELECT * FROM users WHERE collegeId=? AND role='student'", (cid,)
        ).fetchone()
        if row:
            conn.execute(
                "INSERT OR IGNORE INTO projectMembers VALUES(?,?)", (pid, row["id"])
            )
            members.append({
                "collegeId": cid,
                "name": row["name"],
                "contact": row["contact"],
                "batch": row["batch"],
                "section": row["section"]
            })
        else:
            errors.append({"collegeId": cid, "error": "not found"})
    conn.commit()
    conn.close()
    return web.json_response({"id": pid, "members": members, "errors": errors}, status=201)


async def list_projects(request: web.Request):
    gid = request.query.get("groupId")
    conn = get_conn()
    if gid:
        rows = conn.execute("SELECT * FROM projects WHERE groupId=?", (gid,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM projects").fetchall()
    conn.close()
    return web.json_response([dict(r) for r in rows])
