import uuid
import json
from datetime import datetime, timezone, timedelta
from aiohttp import web
from db import get_conn


def _now():
    return datetime.now(timezone.utc).isoformat()


async def create_quiz(request: web.Request):
    d = await request.json()
    qid = str(uuid.uuid4())
    conn = get_conn()
    conn.execute(
        "INSERT INTO quizzes VALUES(?,?,?,?,?,0,NULL)",
        (qid, d["groupId"], d["difficulty"], d["durationSeconds"], "draft")
    )
    conn.commit()
    conn.close()
    return web.json_response({"id": qid}, status=201)


async def select_questions(request: web.Request):
    qid = request.match_info["id"]
    d = await request.json()
    conn = get_conn()
    conn.execute("UPDATE quizQuestions SET selected=0 WHERE quizId=?", (qid,))
    for qid2 in d.get("questionIds", []):
        conn.execute(
            "UPDATE quizQuestions SET selected=1 WHERE id=? AND quizId=?",
            (qid2, qid)
        )
    conn.commit()
    conn.close()
    return web.json_response({"ok": True})


async def publish_quiz(request: web.Request):
    qid = request.match_info["id"]
    conn = get_conn()
    conn.execute(
        "UPDATE quizzes SET status='published', publishedAt=? WHERE id=?",
        (_now(), qid)
    )
    conn.commit()
    conn.close()
    return web.json_response({"ok": True})


async def release_results(request: web.Request):
    qid = request.match_info["id"]
    conn = get_conn()
    conn.execute(
        "UPDATE quizzes SET resultsReleased=1, status='closed' WHERE id=?",
        (qid,)
    )
    conn.commit()
    conn.close()
    return web.json_response({"ok": True})


async def get_quiz_detail(request: web.Request):
    qid = request.match_info["id"]
    role = request.get("role", "professor")
    conn = get_conn()
    quiz = conn.execute("SELECT * FROM quizzes WHERE id=?", (qid,)).fetchone()
    if not quiz:
        conn.close()
        raise web.HTTPNotFound()
    qs = conn.execute(
        "SELECT * FROM quizQuestions WHERE quizId=? AND selected=1", (qid,)
    ).fetchall()
    conn.close()
    if role == "student" and quiz["resultsReleased"] == 0:
        qs = [
            {k: v for k, v in dict(r).items()
             if k not in ("correctOption", "explanation")}
            for r in qs
        ]
    else:
        qs = [dict(r) for r in qs]
    return web.json_response({"quiz": dict(quiz), "questions": qs})


async def start_quiz(request: web.Request):
    qid = request.match_info["id"]
    sid = request["userId"]
    conn = get_conn()
    quiz = conn.execute("SELECT * FROM quizzes WHERE id=?", (qid,)).fetchone()
    if not quiz or quiz["status"] != "published":
        conn.close()
        raise web.HTTPBadRequest(text=json.dumps({"error": "quiz not live"}))

    att = conn.execute(
        "SELECT * FROM quizAttempts WHERE quizId=? AND studentId=?", (qid, sid)
    ).fetchone()

    if att:
        deadline = datetime.fromisoformat(att["deadlineAt"])
        remaining = max(0, int((deadline - datetime.now(timezone.utc)).total_seconds()))
        conn.close()
        return web.json_response({
            "attemptId": att["id"],
            "remainingSeconds": remaining,
            "answers": json.loads(att["answersJson"]) if att["answersJson"] else [],
            "resumed": True
        })

    aid = str(uuid.uuid4())
    started = datetime.now(timezone.utc)
    deadline = started + timedelta(seconds=quiz["durationSeconds"])
    conn.execute(
        "INSERT INTO quizAttempts VALUES(?,?,?,?,?,?,NULL,NULL)",
        (aid, qid, sid, started.isoformat(), deadline.isoformat(), "[]")
    )
    conn.commit()
    qs = conn.execute(
        "SELECT id,body,optionA,optionB,optionC,optionD "
        "FROM quizQuestions WHERE quizId=? AND selected=1",
        (qid,)
    ).fetchall()
    conn.close()
    return web.json_response({
        "attemptId": aid,
        "remainingSeconds": quiz["durationSeconds"],
        "questions": [dict(r) for r in qs],
        "resumed": False
    })


async def save_answers(request: web.Request):
    qid = request.match_info["id"]
    sid = request["userId"]
    d = await request.json()
    conn = get_conn()
    conn.execute(
        "UPDATE quizAttempts SET answersJson=? WHERE quizId=? AND studentId=?",
        (json.dumps(d.get("answers", [])), qid, sid)
    )
    conn.commit()
    conn.close()
    return web.json_response({"ok": True})


async def submit_quiz(request: web.Request):
    qid = request.match_info["id"]
    sid = request["userId"]
    conn = get_conn()
    att = conn.execute(
        "SELECT * FROM quizAttempts WHERE quizId=? AND studentId=?", (qid, sid)
    ).fetchone()
    if not att:
        conn.close()
        raise web.HTTPNotFound()
    if att["submittedAt"]:
        conn.close()
        raise web.HTTPConflict(text=json.dumps({"error": "already submitted"}))

    answers = json.loads(att["answersJson"]) if att["answersJson"] else []
    score = 0
    for a in answers:
        q = conn.execute(
            "SELECT correctOption FROM quizQuestions WHERE id=?", (a["questionId"],)
        ).fetchone()
        if q and a.get("selected") == q["correctOption"]:
            score += 1

    submitted = datetime.now(timezone.utc).isoformat()
    deadline = datetime.fromisoformat(att["deadlineAt"])
    auto = 1 if datetime.now(timezone.utc) > deadline else 0

    conn.execute(
        "UPDATE quizAttempts SET score=?, submittedAt=? WHERE id=?",
        (score, submitted, att["id"])
    )
    conn.commit()
    conn.close()
    return web.json_response({"score": score, "autoFinalized": bool(auto)})
async def save_quiz_questions(request: web.Request):
    qid = request.match_info["id"]
    d = await request.json()
    conn = get_conn()
    for q in d.get("questions", []):
        conn.execute(
            "INSERT INTO quizQuestions VALUES(?,?,?,?,?,?,?,?,0)",
            (str(uuid.uuid4()), qid, q["body"], q["optionA"],
             q["optionB"], q["optionC"], q["optionD"],
             q["correctOption"], q["explanation"])
        )
    conn.commit()
    conn.close()
    return web.json_response({"ok": True, "saved": len(d.get("questions", []))})


async def active_quizzes(request: web.Request):
    sid = request["userId"]
    conn = get_conn()
    rows = conn.execute(
        "SELECT q.id, q.difficulty, q.durationSeconds, q.status, q.resultsReleased "
        "FROM quizzes q "
        "JOIN enrollments e ON e.groupId = q.groupId "
        "WHERE e.studentId = ? AND q.status = 'published'",
        (sid,)
    ).fetchall()
    conn.close()
    return web.json_response([dict(r) for r in rows])

