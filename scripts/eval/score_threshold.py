"""آزمایش آستانه‌ی امتیاز کسینوسی: آیا امتیاز بهترین parent، سؤال جواب‌دار را از بی‌جواب جدا می‌کند؟

برای هر سؤال فقط امتیاز بهترین parent (ردیف اول جست‌وجو) را حساب می‌کند؛ LLM صدا زده نمی‌شود.
گروه‌ها:
  answerable = سؤال‌های ۵۰تایی که جوابشان در متن بازیابی‌شده بود (in_context)
  A / B      = سؤال‌های بی‌جواب (A: لحظه‌ای/شخصی، B: دانش عمومی)

اجرا: python scripts/eval/score_threshold.py --output reports/score_threshold.json
نیاز: Docker روشن (فقط دیتابیس؛ بدون .env چون LLM لازم نیست).
"""
import argparse
import json
import statistics
import sys

import psycopg
from pgvector.psycopg import register_vector

from dana.config import ROOT
from dana.embed import load_model
from dana.search_pg import DSN, search

THRESHOLDS = [round(0.70 + 0.02 * i, 2) for i in range(12)]  # 0.70 تا 0.92


def top_score(model, conn, question: str) -> float:
    rows = search(model, conn, question, 3)
    return float(rows[0][3]) if rows else 0.0  # ستون ۴ = best


def describe(name: str, scores: list[float]) -> None:
    xs = sorted(scores)
    print(f"{name}: n={len(xs)}  min={xs[0]:.3f}  median={statistics.median(xs):.3f}  max={xs[-1]:.3f}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--rag", default="reports/rag_soft_n50_seed1.json")
    ap.add_argument("--offtopic", default="data/offtopic_questions.json")
    ap.add_argument("--output", required=True)
    a = ap.parse_args()

    out_path = ROOT / a.output
    if out_path.exists():
        raise SystemExit(f"فایل وجود دارد و بازنویسی نمی‌شود: {out_path}")

    with open(ROOT / a.rag, encoding="utf-8") as f:
        rag = json.load(f)
    with open(ROOT / a.offtopic, encoding="utf-8") as f:
        off = json.load(f)

    items = [("answerable", r["question"]) for r in rag if r["in_context"]]
    items += [(q["group"], q["question"]) for q in off]

    model = load_model()
    rows = []
    with psycopg.connect(DSN) as conn:
        register_vector(conn)
        for group, question in items:
            rows.append({"group": group, "question": question, "score": top_score(model, conn, question)})

    by = {g: [r["score"] for r in rows if r["group"] == g] for g in ("answerable", "A", "B")}
    print()
    describe("answerable", by["answerable"])
    describe("A (لحظه‌ای/شخصی)", by["A"])
    describe("B (دانش عمومی)", by["B"])

    print("\nآستانه | جواب‌دار نگه‌داشته‌شده | A ردشده | B ردشده")
    for t in THRESHOLDS:
        kept = sum(s >= t for s in by["answerable"]) / len(by["answerable"])
        rej_a = sum(s < t for s in by["A"]) / len(by["A"])
        rej_b = sum(s < t for s in by["B"]) / len(by["B"])
        print(f"{t:.2f}   | {kept:6.0%}               | {rej_a:5.0%}   | {rej_b:5.0%}")

    out_path.parent.mkdir(exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    print("\nذخیره شد:", out_path)


if __name__ == "__main__":
    main()