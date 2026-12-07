"""دقت RAG روی سؤال‌های یک فایل SQuAD (train.json یا test.json).

هر سؤال را می‌پرسد، جواب مدل را با جواب طلایی مقایسه می‌کند و دقت را حساب می‌کند.
نتیجه‌ی هر سؤال بلافاصله در یک فایل JSONL ذخیره می‌شود؛ اگر اجرا قطع شد،
دوباره با همان دستور اجرا کن تا از جای قطع‌شده ادامه بدهد.

اجرا (جای فایل: scripts/eval/eval_all.py):
    python scripts/eval/eval_all.py --input data/raw/train.json --output reports/eval_train.jsonl --limit 20
    python scripts/eval/eval_all.py --input data/raw/train.json --output reports/eval_train.jsonl --workers 6
    python scripts/eval/eval_all.py --output reports/eval_train.jsonl --summary-only

معیار «درست»: متن جواب طلایی (بعد از normalize_text) داخل جواب مدل باشد.
این معیار سخت‌گیرانه است؛ پس دقت واقعی کمی بیشتر از عدد گزارش‌شده است.
"""
import argparse
import json
import math
import random
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import psycopg
from dotenv import load_dotenv
from openai import OpenAIError
from pgvector.psycopg import register_vector

from dana.config import ROOT
from dana.embed import load_model
from dana.evaluation import load_questions
from dana.llm import load_config, make_client
from dana.preprocess import normalize_text
from dana.rag import answer_question
from dana.search_pg import DSN, search

IDK = "نمی‌دانم"
PRICE_IN = 0.15 / 1_000_000   # دلار به‌ازای هر توکن ورودی (قیمت لیست gpt-4o-mini)
PRICE_OUT = 0.60 / 1_000_000  # دلار به‌ازای هر توکن خروجی
RETRIES = 2


def load_done_ids(path) -> set:
    """شناسه‌ی سؤال‌هایی که قبلاً در فایل خروجی ذخیره شده‌اند."""
    done = set()
    if path.exists():
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    done.add(json.loads(line)["id"])
    return done


def ask_one(q, k, ctx):
    """یک سؤال را می‌پرسد و ردیف نتیجه را برمی‌گرداند."""
    golds = [normalize_text(g) for g in q["expected"]]
    golds = [g for g in golds if g]

    conn = getattr(ctx["local"], "conn", None)
    if conn is None:  # هر thread اتصال دیتابیس خودش را دارد
        conn = psycopg.connect(DSN, autocommit=True)
        register_vector(conn)
        ctx["local"].conn = conn

    rows_seen = []

    def search_fn(question, kk):
        with ctx["search_lock"]:  # مدل embedding را یک‌به‌یک صدا می‌زنیم
            rows = search(ctx["model"], conn, question, kk)
        rows_seen.extend(rows)
        return rows

    last_error = None
    for _ in range(RETRIES + 1):
        try:
            rows_seen.clear()
            res = answer_question(q["question"], search_fn, ctx["client"], ctx["llm_model"], k=k)
            break
        except OpenAIError as error:
            last_error = error
    else:
        return {"id": q["id"], "question": q["question"], "error": str(last_error)}

    context = " ".join(normalize_text(row[2]) for row in rows_seen)
    answer = normalize_text(res.answer)
    return {
        "id": q["id"],
        "question": q["question"],
        "gold": q["expected"],
        "answer": res.answer,
        "parent_ids": [s.parent_id for s in res.sources],
        "in_context": any(g in context for g in golds),
        "in_answer": any(g in answer for g in golds),
        "idk": IDK in res.answer,
        "prompt_tokens": res.llm.prompt_tokens or 0,
        "completion_tokens": res.llm.completion_tokens or 0,
        "seconds": res.llm.seconds,
    }


def interval(successes: int, n: int) -> str:
    """بازه‌ی اطمینان ۹۵٪ (تقریب نرمال) به‌صورت متن."""
    if n == 0:
        return "-"
    p = successes / n
    half = 1.96 * math.sqrt(p * (1 - p) / n)
    return f"{p:.1%} (±{half:.1%})"


def summarize(path) -> None:
    rows = []
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    errors = [r for r in rows if "error" in r]
    ok = [r for r in rows if "error" not in r]
    n = len(ok)
    if n == 0:
        print("هنوز نتیجه‌ای نیست.")
        return

    in_ctx = [r for r in ok if r["in_context"]]
    correct = sum(r["in_answer"] for r in ok)
    correct_given_ctx = sum(r["in_answer"] for r in in_ctx)
    idk_with_ctx = sum(r["idk"] for r in in_ctx)
    idk_without_ctx = sum(r["idk"] for r in ok if not r["in_context"])
    tokens_in = sum(r["prompt_tokens"] for r in ok)
    tokens_out = sum(r["completion_tokens"] for r in ok)
    cost = tokens_in * PRICE_IN + tokens_out * PRICE_OUT

    print(f"سؤال پاسخ‌داده‌شده: {n} | خطا (کنار گذاشته شد): {len(errors)}")
    print(f"دقت کل (جواب طلایی در جواب مدل): {correct}/{n} = {interval(correct, n)}")
    print(f"بازیابی (جواب طلایی در متن منابع): {len(in_ctx)}/{n} = {interval(len(in_ctx), n)}")
    print(f"تولید (درست، به شرط وجود جواب در منابع): {correct_given_ctx}/{len(in_ctx)} = {interval(correct_given_ctx, len(in_ctx))}")
    print(f"«نمی‌دانم» با وجود جواب در منابع: {idk_with_ctx} | «نمی‌دانم» وقتی جواب در منابع نبود: {idk_without_ctx}")
    print(f"توکن: ورودی {tokens_in:,} | خروجی {tokens_out:,} | هزینه‌ی تقریبی: ${cost:.2f}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(dotenv_path=ROOT / ".env")

    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/raw/train.json")
    ap.add_argument("--output", required=True, help="فایل JSONL نتیجه (قابل ادامه)")
    ap.add_argument("-k", type=int, default=3)
    ap.add_argument("--workers", type=int, default=4, help="تعداد درخواست همزمان")
    ap.add_argument("--limit", type=int, default=None, help="فقط N سؤال (نمونه‌ی تصادفی)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--summary-only", action="store_true")
    a = ap.parse_args()

    out_path = ROOT / a.output
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if a.summary_only:
        summarize(out_path)
        return

    questions = load_questions(ROOT / a.input)  # سؤال بدون جواب غیرخالی را کنار می‌گذارد
    if a.limit:
        questions = random.Random(a.seed).sample(questions, min(a.limit, len(questions)))
    done = load_done_ids(out_path)
    todo = [q for q in questions if q["id"] not in done]
    print(f"کل: {len(questions)} | قبلاً انجام شده: {len(done)} | مانده: {len(todo)}")

    config = load_config()
    ctx = {
        "client": make_client(config),
        "llm_model": config.model,
        "model": load_model(),
        "search_lock": threading.Lock(),
        "local": threading.local(),
    }
    write_lock = threading.Lock()

    with open(out_path, "a", encoding="utf-8") as out, ThreadPoolExecutor(a.workers) as pool:
        futures = [pool.submit(ask_one, q, a.k, ctx) for q in todo]
        for i, fut in enumerate(as_completed(futures), start=1):
            row = fut.result()
            with write_lock:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                out.flush()
            if i % 50 == 0:
                print(f"{i}/{len(todo)}", flush=True)

    summarize(out_path)


if __name__ == "__main__":
    main()