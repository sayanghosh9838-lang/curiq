import uuid
from aiohttp import web
from db import get_conn


async def mark_attendance(request: web.Request):
    d = await request.json()
    conn = get_conn()
    for e in d.get("entries", []):
        conn.execute(
            "INSERT OR REPLACE INTO attendance VALUES(?,?,?,?,?)",
            (str(uuid.uuid4()), d["groupId"], e["studentId"], d["date"], e["present"])
        )
    conn.commit()
    conn.close()
    return web.json_response({"ok": True, "marked": len(d.get("entries", []))})


async def history(request: web.Request):
    sid = request.query.get("studentId")
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM attendance WHERE studentId=? ORDER BY date", (sid,)
    ).fetchall()
    conn.close()
    return web.json_response([dict(r) for r in rows])


async def summary(request: web.Request):
    gid = request.query.get("groupId")
    conn = get_conn()
    rows = conn.execute(
        "SELECT u.collegeId, u.name, "
        "COUNT(a.id) AS totalDays, SUM(a.present) AS presentDays "
        "FROM users u "
        "LEFT JOIN enrollments e ON e.studentId=u.id AND e.groupId=? "
        "LEFT JOIN attendance a ON a.studentId=u.id AND a.groupId=? "
        "WHERE e.studentId IS NOT NULL AND u.role='student' "
        "GROUP BY u.id",
        (gid, gid)
    ).fetchall()
    conn.close()
    out = []
    for r in rows:
        pct = (r["presentDays"] or 0) / r["totalDays"] * 100 if r["totalDays"] else 0
        out.append({
            "collegeId": r["collegeId"],
            "name": r["name"],
            "percentage": round(pct, 1),
            "below75": pct < 75
        })
    return web.json_response(out)
