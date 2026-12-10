"""اجرای RAG روی نمونه‌ای از سؤال‌های test.json و جدا کردن خطای بازیابی از خطای LLM.

اجرا: python scripts/eval/rag_sample.py -n 10 --output reports/rag_sample_n10.json
نیاز: Docker روشن و فایل .env.
"""
import argparse
import json
import random
import sys

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

from dana.config import ROOT
from dana.embed import load_model
from dana.llm import load_config, make_client
from dana.preprocess import normalize_text
from dana.rag import answer_question
from dana.rag import answer_with_tools
from dana.search_pg import DSN, search


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(dotenv_path=ROOT / ".env")

    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("-k", type=int, default=3)
    ap.add_argument("--output", required=True)
    ap.add_argument("--agent", action="store_true")
    ap.add_argument("--input", default="data/raw/test.json")
    a = ap.parse_args()

    out_path = ROOT / a.output
    if out_path.exists():
        raise SystemExit(f"فایل وجود دارد و بازنویسی نمی‌شود: {out_path}")

    with open(ROOT / a.input, encoding="utf-8") as f:
        data = json.load(f)
    questions = [
        q for art in data["data"] for p in art["paragraphs"] for q in p["qas"]
    ]
    picked = random.Random(a.seed).sample(questions, a.n)

    config = load_config()
    client = make_client(config)
    model = load_model()

    rows = []
    with psycopg.connect(DSN) as conn:
        register_vector(conn)

        # متن parent ها را برای تطبیق جواب طلایی نگه می‌داریم
        texts = {}

        def search_fn(question, k):
            res = search(model, conn, question, k)
            for pid, _title, text, *_ in res:
                texts[pid] = text
            return res

        for q in picked:
            golds = [normalize_text(x["text"]) for x in q["answers"] if x["text"].strip()]
            ask_fn = answer_with_tools if a.agent else answer_question
            res = ask_fn(q["question"], search_fn, client, config.model, k=a.k)
            info = res.agent if a.agent else res.llm
            ctx = " ".join(normalize_text(texts[s.parent_id]) for s in res.sources)
            ans = normalize_text(res.answer)
            rows.append(
                {
                    "id": q["id"],
                    "question": q["question"],
                    "gold": [x["text"] for x in q["answers"]],
                    "answer": res.answer,
                    "parent_ids": [s.parent_id for s in res.sources],
                    "in_context": any(g in ctx for g in golds),
                    "in_answer": any(g in ans for g in golds),
                    "prompt_tokens": info.prompt_tokens,
                    "completion_tokens": info.completion_tokens,
                    "seconds": info.seconds,
                }
            )

    out_path.parent.mkdir(exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

    n = len(rows)
    print(f"n={n}")
    print("جواب طلایی در متن ۳ parent:", sum(r["in_context"] for r in rows))
    print("جواب طلایی در جواب LLM (خام):", sum(r["in_answer"] for r in rows))
    print("در متن بود ولی در جواب نبود (ب):", sum(r["in_context"] and not r["in_answer"] for r in rows))
    print("در متن نبود (الف):", sum(not r["in_context"] for r in rows))
    print("ذخیره شد:", out_path)


if __name__ == "__main__":
    main()