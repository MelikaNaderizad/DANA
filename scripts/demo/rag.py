"""اجرای RAG روی یک سؤال: بازیابی ← prompt ← LLM.

اجرا: python scripts/demo/rag.py "سؤال من" -k 3
نیاز: Docker روشن، و فایل .env با LLM_BASE_URL و LLM_API_KEY و LLM_MODEL.
"""
import argparse
import sys

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

from dana.config import ROOT
from dana.embed import load_model
from dana.llm import load_config, make_client
from dana.rag import answer_question
from dana.search_pg import DSN, search

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(dotenv_path=ROOT / ".env")

    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("-k", type=int, default=3)
    a = ap.parse_args()

    config = load_config()
    client = make_client(config)
    model = load_model()

    with psycopg.connect(DSN) as conn:
        register_vector(conn)

        def search_fn(question, k):
            return search(model, conn, question, k)

        result = answer_question(a.query, search_fn, client, config.model, k=a.k)

    print("\nجواب:", result.answer)
    print("\nمنبع‌ها:")
    for s in result.sources:
        print(f"  [{s.number}] parent={s.parent_id} | {s.title}")
    print(
        f"\nمدل: {result.llm.model} | توکن ورودی: {result.llm.prompt_tokens}"
        f" | توکن خروجی: {result.llm.completion_tokens} | ثانیه: {result.llm.seconds:.2f}"
    )