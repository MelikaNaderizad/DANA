"""سنجش بازیابی روی سؤال‌های test: Hit@k و MRR.

اجرا:
    python scripts/eval/evaluate_retrieval.py --limit 20     # آزمایش سریع
    python scripts/eval/evaluate_retrieval.py                # همه‌ی ۱۰۰۰ سؤال
"""
import argparse
import json

import psycopg
from pgvector.psycopg import register_vector

from dana.config import DATA_PROCESSED, ROOT
from dana.embed import MODEL_NAME, load_model
from dana.evaluation import evaluate, load_questions, rows_to_results
from dana.search_pg import DSN, search


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/raw/test.json")
    ap.add_argument("--output", default="reports/retrieval_baseline.json")
    ap.add_argument("--label", default="baseline", help="نام این تنظیمات در گزارش")
    ap.add_argument("-k", type=int, default=10, help="عمق جست‌وجو (تعداد parent)")
    ap.add_argument("--limit", type=int, default=None, help="فقط N سؤال اول")
    a = ap.parse_args()

    questions = load_questions(ROOT / a.input)
    if a.limit:
        questions = questions[: a.limit]
    print(f"{len(questions)} سؤال، k={a.k}")

    model = load_model()
    with psycopg.connect(DSN) as conn:
        register_vector(conn)

        def search_fn(question, k):
            try:
                return rows_to_results(search(model, conn, question, k=k))
            except Exception:
                conn.rollback()
                raise

        ks = tuple(x for x in (1, 3, 5, 10) if x <= a.k)
        report = evaluate(search_fn, questions, k=a.k, ks=ks)

    report = {
        "label": a.label,
        "config": {
            "method": "parent-child (pgvector)",
            "model": MODEL_NAME,
            "k": a.k,
            "data_dir": DATA_PROCESSED.name,
        },
        **report,
    }
    out_path = ROOT / a.output
    out_path.parent.mkdir(exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\nارزیابی‌شده: {report['n_evaluated']}/{report['n_questions']} | خطا: {report['n_errors']}")
    print(f"میانگین طول parent برگشتی: {report['avg_parent_chars']:.0f} کاراکتر")
    for name, value in report["metrics"].items():
        print(f"{name:8s} {value:.4f}")
    print("ذخیره شد:", out_path)


if __name__ == "__main__":
    main()