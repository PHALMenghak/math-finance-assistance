import os
import time
import httpx
import psycopg
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()
DATABASE_URL = os.environ["DATABASE_URL"]
MODEL_URL = os.environ["MODEL_URL"]


def get_conn():
    return psycopg.connect(DATABASE_URL, autocommit=True)


@app.on_event("startup")
def init_db():
    for _ in range(20):
        try:
            with get_conn() as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS tutor_logs (
                        id SERIAL PRIMARY KEY,
                        prompt TEXT NOT NULL,
                        reply TEXT NOT NULL,
                        latency_ms REAL NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )
            return
        except Exception:
            time.sleep(1)


class ChatRequest(BaseModel):
    prompt: str
    max_new_tokens: int = 200
    temperature: float = 0.1


@app.get("/api/health")
def health():
    with get_conn() as conn:
        conn.execute("SELECT 1;")
    r = httpx.get(f"{MODEL_URL}/health", timeout=5.0)
    r.raise_for_status()
    return {"api": "ok", "database": "ok", "model": "ok"}


@app.post("/api/chat")
def chat(req: ChatRequest):
    resp = httpx.post(
        f"{MODEL_URL}/generate",
        json={
            "prompt": req.prompt,
            "max_new_tokens": req.max_new_tokens,
            "temperature": req.temperature,
        },
        timeout=90.0,
    )
    resp.raise_for_status()
    data = resp.json()

    with get_conn() as conn:
        conn.execute(
            "INSERT INTO tutor_logs (prompt, reply, latency_ms) VALUES (%s, %s, %s);",
            (req.prompt, data["text"], data["latency_ms"]),
        )
    return data


@app.get("/api/stats")
def stats():
    with get_conn() as conn:
        row = conn.execute(
            "SELECT COUNT(*), COALESCE(ROUND(AVG(latency_ms)::numeric, 1), 0) FROM tutor_logs;"
        ).fetchone()
    return {"total_solved": row[0], "avg_latency_ms": float(row[1])}


@app.get("/api/history")
def history():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, prompt, reply, latency_ms FROM tutor_logs ORDER BY id DESC LIMIT 5;"
        ).fetchall()
    return [
        {"id": r[0], "prompt": r[1], "reply": r[2], "latency_ms": r[3]}
        for r in rows
    ]
