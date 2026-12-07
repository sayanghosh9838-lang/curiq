# C:\Users\amd\Documents\curiq\app\main.py
import asyncio
import json
import uuid
from datetime import datetime, timezone
from aiohttp import web
from config import HOST, PORT
from db import init_db, get_conn
from auth import login, auth_middleware
from ai.worker import worker_loop, QUEUE


@web.middleware
async def error_middleware(request, handler):
    try:
        return await handler(request)
    except web.HTTPException as e:
        return web.json_response({"error": e.reason or "error"}, status=e.status)
    except Exception as e:
        return web.json_response(
            {"error": str(e) or type(e).__name__, "status": 500},
            status=500
        )


def create_app():

    app = web.Application(middlewares=[error_middleware, auth_middleware])

    async def on_startup(app):
        init_db()
        app["job_worker"] = asyncio.create_task(worker_loop())
        print(f"[curiq] API listening on http://{HOST}:{PORT}")

    async def on_cleanup(app):
        app["job_worker"].cancel()

    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)

    # ---------- health ----------
    async def health(request):
        return web.json_response({"status": "ok"})

    # ---------- me ----------
    async def me(request):
        conn = get_conn()
        row = conn.execute(
            "SELECT id,name,role,collegeId,email FROM users WHERE id=?",
            (request["userId"],)
        ).fetchone()
        conn.close()
        return web.json_response(dict(row))

    # ---------- AI job creators ----------
    def _make_job(kind):
        async def handler(request):
            d = await request.json()
            job_id = str(uuid.uuid4())
            conn = get_conn()
            conn.execute(
                "INSERT INTO aiJobs VALUES(?,?,?,?, 'running', NULL, ?, NULL)",
                (job_id, d.get("groupId", ""), kind, json.dumps(d),
                 datetime.now(timezone.utc).isoformat())
            )
            conn.commit()
            conn.close()
            await QUEUE.put(job_id)
            return web.json_response({"jobId": job_id}, status=202)
        return handler

    # ---------- AI job poller ----------
    async def get_job(request):
        jid = request.match_info["id"]
        conn = get_conn()
        row = conn.execute("SELECT * FROM aiJobs WHERE id=?", (jid,)).fetchone()
        conn.close()
        if not row:
            raise web.HTTPNotFound()
        d = dict(row)
        if d["outputJson"]:
            d["outputJson"] = json.loads(d["outputJson"])
        else:
            d["outputJson"] = {}
        return web.json_response(d)

    # ---------- register routes ----------
    from routers import groups, topics, quiz, attendance, viva, projects

    app.router.add_get("/health", health)
    app.router.add_post("/auth/login", login)
    app.router.add_get("/me", me)

    # groups
    app.router.add_get("/groups", groups.list_groups)
    app.router.add_post("/groups", groups.create_group)
    app.router.add_post("/groups/{id}/students", groups.add_students)
    app.router.add_get("/groups/{id}/students", groups.list_students)
    app.router.add_get("/groups/{groupId}/topics", topics.group_topics)

    # topics
    app.router.add_post("/topics", topics.create_topic)
    app.router.add_patch("/topics/{id}", topics.patch_topic)
    app.router.add_delete("/topics/{id}", topics.delete_topic)
    app.router.add_post("/topics/{id}/subtopics", topics.add_subtopics)
    app.router.add_get("/topics", topics.list_topics)

    # ai jobs
    app.router.add_post("/ai/subtopics", _make_job("subtopics"))
    app.router.add_post("/ai/vivaQuestions", _make_job("vivaQuestions"))
    app.router.add_post("/ai/quizMcqs", _make_job("quizMcqs"))
    app.router.add_get("/ai/jobs/{id}", get_job)

    # viva
    app.router.add_post("/vivas", viva.create_viva)
    app.router.add_get("/vivas/{id}", viva.get_viva)
    app.router.add_post("/vivas/{id}/scores", viva.set_score)
    app.router.add_post("/vivas/{id}/questions", viva.save_viva_questions)
    app.router.add_get("/vivas/{id}/queue", viva.student_queue)
    app.router.add_patch("/vivas/{id}/queue/{queueId}", viva.advance_queue)

    # quiz
    app.router.add_post("/quizzes", quiz.create_quiz)
    app.router.add_get("/quizzes/active", quiz.active_quizzes)
    app.router.add_patch("/quizzes/{id}/selection", quiz.select_questions)
    app.router.add_post("/quizzes/{id}/questions", quiz.save_quiz_questions)
    app.router.add_post("/quizzes/{id}/publish", quiz.publish_quiz)
    app.router.add_post("/quizzes/{id}/releaseResults", quiz.release_results)
    app.router.add_get("/quizzes/{id}", quiz.get_quiz_detail)
    app.router.add_post("/quizzes/{id}/start", quiz.start_quiz)
    app.router.add_post("/quizzes/{id}/save", quiz.save_answers)
    app.router.add_post("/quizzes/{id}/submit", quiz.submit_quiz)

    # attendance
    app.router.add_post("/attendance", attendance.mark_attendance)
    app.router.add_get("/attendance/history", attendance.history)
    app.router.add_get("/attendance/summary", attendance.summary)

    # projects
    app.router.add_post("/projects", projects.create_project)
    app.router.add_get("/projects", projects.list_projects)

    return app


if __name__ == "__main__":
    web.run_app(create_app(), host=HOST, port=PORT)
