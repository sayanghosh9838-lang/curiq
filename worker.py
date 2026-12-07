import asyncio
import json
from datetime import datetime, timezone
import aiohttp as aio_client
from db import get_conn
from config import LLM_HOST, LLM_PORT
from ai import prompts, schemas

QUEUE: asyncio.Queue = asyncio.Queue()
LLM_URL = f"http://{LLM_HOST}:{LLM_PORT}/v1/chat/completions"


async def call_llm(system: str, user: str, schema: dict) -> dict:
    body = {
        "model": "local",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user}
        ],
        "temperature": 0.3,
        "max_tokens": 2048,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "output", "schema": schema, "strict": True}
        }
    }
    async with aio_client.ClientSession() as session:
        async with session.post(
            LLM_URL, json=body, timeout=aio_client.ClientTimeout(total=120)
        ) as resp:
            data = await resp.json()
            return json.loads(data["choices"][0]["message"]["content"])


async def process_job(job_id: str):
    conn = get_conn()
    job = conn.execute("SELECT * FROM aiJobs WHERE id=?", (job_id,)).fetchone()
    conn.close()
    if not job:
        return
    inp = json.loads(job["inputJson"])
    kind = job["kind"]
    try:
        if kind == "subtopics":
            out = await call_llm(
                prompts.SYSTEM,
                prompts.subtopics_prompt(
                    inp["subject"], inp["classYear"], inp["batch"],
                    inp["topicTitle"], inp.get("topicDesc", "")
                ),
                schemas.SUBTOPICS_SCHEMA
            )
        elif kind == "vivaQuestions":
            out = await call_llm(
                prompts.SYSTEM,
                prompts.viva_prompt(
                    inp["subject"], inp["classYear"],
                    inp["topicTitles"], inp["difficulty"], inp.get("count", 5)
                ),
                schemas.VIVA_SCHEMA
            )
        elif kind == "quizMcqs":
            out = await call_llm(
                prompts.SYSTEM,
                prompts.mcq_prompt(
                    inp["subject"], inp["classYear"],
                    inp["topicTitles"], inp["difficulty"], inp.get("count", 15)
                ),
                schemas.MCQ_SCHEMA
            )
        else:
            raise ValueError(f"unknown kind {kind}")
        conn = get_conn()
        conn.execute(
            "UPDATE aiJobs SET status='done', outputJson=?, finishedAt=? WHERE id=?",
            (json.dumps(out), datetime.now(timezone.utc).isoformat(), job_id)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        conn = get_conn()
        conn.execute(
            "UPDATE aiJobs SET status='error', outputJson=? WHERE id=?",
            (json.dumps({"error": str(e)}), job_id)
        )
        conn.commit()
        conn.close()


async def worker_loop():
    while True:
        job_id = await QUEUE.get()
        await process_job(job_id)
