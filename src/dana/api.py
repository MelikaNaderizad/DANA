"""API وب دانا: یک endpoint که سؤال را می‌گیرد و جواب RAG را به فرانت می‌دهد.

اجرا:  uvicorn dana.api:app --port 8000
نیاز:  Docker روشن (دیتابیس) و فایل .env با LLM_BASE_URL و LLM_API_KEY و LLM_MODEL.
"""
import logging
from contextlib import asynccontextmanager

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import OpenAIError
from pgvector.psycopg import register_vector
from pydantic import BaseModel, Field

from dana.config import ROOT
from dana.embed import load_model
from dana.llm import load_config, make_client
from dana.rag import answer_question, answer_with_tools
from dana.search_pg import DSN, search

from typing import Literal
from dana.rewrite import rewrite_question


log = logging.getLogger("dana.api")

# مدل embedding و client سنگین‌اند؛ یک بار موقع بالا آمدن سرور ساخته می‌شوند
state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv(dotenv_path=ROOT / ".env")
    config = load_config()
    state["config"] = config
    state["client"] = make_client(config)
    state["model"] = load_model()
    yield
    state.clear()


app = FastAPI(title="Dana", lifespan=lifespan)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    k: int = Field(default=3, ge=1, le=10)


@app.post("/api/ask")
def ask(req: AskRequest):
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="سؤال خالی است.")

    found = []  # ردیف‌های جست‌وجو؛ متن منبع‌ها را از اینجا برمی‌داریم

    try:
        with psycopg.connect(DSN) as conn:
            register_vector(conn)

            def search_fn(q, k):
                rows = search(state["model"], conn, q, k)
                found.extend(rows)
                return rows

            result = answer_question(
                question, search_fn, state["client"], state["config"].model, k=req.k
            )
    except psycopg.Error:
        log.exception("خطای دیتابیس")
        raise HTTPException(status_code=503, detail="اتصال به دیتابیس برقرار نشد.")
    except OpenAIError:
        log.exception("خطای LLM")
        raise HTTPException(status_code=502, detail="اتصال به مدل زبانی برقرار نشد.")

    # found[i] = (id, title, text, best, n_hits, best_sentence)؛ ترتیبش همان ترتیب منبع‌هاست
    sources = [
        {"n": s.number, "title": s.title, "text": found[i][2]}
        for i, s in enumerate(result.sources)
    ]
    return {
        "answer": result.answer,
        "sources": sources,
        "model": result.llm.model,
        "prompt_tokens": result.llm.prompt_tokens,
        "seconds": round(result.llm.seconds, 1),
    }



class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class AgentAskRequest(AskRequest):
    history: list[ChatMessage] = Field(default_factory=list)

@app.post("/api/agent")
def ask_agent(req: AgentAskRequest):
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="سؤال خالی است.")

    found = []  # ردیف‌های جست‌وجو؛ متن منبع‌ها را از اینجا برمی‌داریم

    try:
        with psycopg.connect(DSN) as conn:
            register_vector(conn)

            def search_fn(q, k):
                rows = search(state["model"], conn, q, k)
                found.extend(rows)
                return rows
            history = [
                message.model_dump()
                for message in req.history
            ]

            rewritten_question = rewrite_question(
                question,
                history,
                state["client"],
                state["config"].model
            )
            print("ORIGINAL QUESTION:", question, flush=True)
            print("HISTORY:", history, flush=True)
            print("REWRITTEN QUESTION:", rewritten_question, flush=True)

            result = answer_with_tools(
                rewritten_question,
                search_fn,
                state["client"],
                state["config"].model,
                k=req.k
            )
            print("AGENT RESULT:", result, flush=True)
            print("AGENT RESULT TYPE:", type(result), flush=True)
            print("AGENT ATTRIBUTES:", vars(result), flush=True)

    except psycopg.Error:
        log.exception("خطای دیتابیس")
        raise HTTPException(status_code=503, detail="اتصال به دیتابیس برقرار نشد.")
    except OpenAIError:
        log.exception("خطای LLM")
        raise HTTPException(status_code=502, detail="اتصال به مدل زبانی برقرار نشد.")

    compact = result.answer.replace("\u200c", "").replace(" ", "")
    is_idk = "نمیدانم" in compact and len(compact) < 40

    sources = [] if is_idk else [
        {"n": s.number, "title": s.title, "text": found[i][2]}
        for i, s in enumerate(result.sources)
    ]

    return {
        "answer": result.answer,
        "steps": [
            {"name": s.name, "arguments": s.arguments, "result": s.result[:300]}
            for s in result.agent.steps
        ],
        "sources": sources,
        "hit_step_limit": result.agent.hit_step_limit,
        "model": result.agent.model,
        "prompt_tokens": result.agent.prompt_tokens,
        "seconds": round(result.agent.seconds, 1),
    }
