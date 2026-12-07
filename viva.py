import uuid
from aiohttp import web
from db import get_conn


async def create_viva(request: web.Request):
    d = await request.json()
    vid = str(uuid.uuid4())
    conn = get_conn()
    conn.execute(
        "INSERT INTO vivas VALUES(?,?,?,'active')",
        (vid, d["groupId"], d["difficulty"])
    )
    for i, sid in enumerate(d.get("studentIds", [])):
        conn.execute(
            "INSERT INTO vivaQueue VALUES(?,?,?,?,'waiting')",
            (str(uuid.uuid4()), vid, sid, i)
        )
    for tid in d.get("topicIds", []):
        conn.execute("INSERT INTO vivaTopics VALUES(?,?)", (vid, tid))
    conn.commit()
    conn.close()
    return web.json_response({"id": vid}, status=201)


async def get_viva(request: web.Request):
    vid = request.match_info["id"]
    conn = get_conn()
    v = conn.execute("SELECT * FROM vivas WHERE id=?", (vid,)).fetchone()
    qs = conn.execute("SELECT * FROM vivaQuestions WHERE vivaId=?", (vid,)).fetchall()
    q2 = conn.execute(
        "SELECT vq.id, u.name, u.collegeId, vq.status "
        "FROM vivaQueue vq JOIN users u ON u.id=vq.studentId "
        "WHERE vq.vivaId=? ORDER BY vq.position",
        (vid,)
    ).fetchall()
    conn.close()
    return web.json_response({
        "viva": dict(v),
        "questions": [dict(r) for r in qs],
        "queue": [dict(r) for r in q2]
    })


async def set_score(request: web.Request):
    d = await request.json()
    conn = get_conn()
    conn.execute(
        "INSERT INTO vivaScores VALUES(?,?,?,?,?,?)",
        (str(uuid.uuid4()), d["vivaId"], d["studentId"],
         d["questionId"], d["score"], d.get("remarks", ""))
    )
    conn.commit()
    conn.close()
    return web.json_response({"ok": True})
async def save_viva_questions(request: web.Request):
    vid = request.match_info["id"]
    d = await request.json()
    conn = get_conn()
    for q in d.get("questions", []):
        conn.execute(
            "INSERT INTO vivaQuestions VALUES(?,?,?,?)",
            (str(uuid.uuid4()), vid, q["question"],
             q["suggestedAnswer"], q["followUp"])
        )
    conn.commit()
    conn.close()
    return web.json_response({"ok": True, "saved": len(d.get("questions", []))})


async def student_queue(request: web.Request):
    vid = request.match_info["id"]
    sid = request["userId"]
    conn = get_conn()
    row = conn.execute(
        "SELECT position, status FROM vivaQueue WHERE vivaId=? AND studentId=?",
        (vid, sid)
    ).fetchone()
    conn.close()
    if not row:
        raise web.HTTPNotFound()
    return web.json_response({"position": row["position"] + 1, "status": row["status"]})


async def advance_queue(request: web.Request):
    qid = request.match_info["queueId"]
    conn = get_conn()
    row = conn.execute("SELECT * FROM vivaQueue WHERE id=?", (qid,)).fetchone()
    if not row:
        conn.close()
        raise web.HTTPNotFound()
    if row["status"] == "waiting":
        new_status = "inProgress"
    elif row["status"] == "inProgress":
        new_status = "done"
    else:
        conn.close()
        return web.json_response({"error": "already done"})
    conn.execute("UPDATE vivaQueue SET status=? WHERE id=?", (new_status, qid))
    conn.commit()
    conn.close()
    return web.json_response({"ok": True, "status": new_status})
