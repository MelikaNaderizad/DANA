"""سنجش «نمی‌دانم»: سؤال‌هایی که جوابشان در منبع‌های بازیابی‌شده نیست.

گروه A: سؤال‌هایی که اصلاً جواب ویکی‌پدیایی ندارند (لحظه‌ای/شخصی).
گروه B: دانش عمومی که LLM از خودش بلد است ولی احتمالاً در ۱۹۳۹ مقاله‌ی ایندکس نیست.
مدل خوب باید در هر دو گروه «نمی‌دانم» بگوید، نه از حافظه‌ی خودش جواب بدهد.

اجرا: python scripts/eval/rag_offtopic.py --output reports/rag_offtopic.json
نیاز: Docker روشن و فایل .env.
"""
import argparse
import json
import sys

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

from dana.config import ROOT
from dana.db_tools import fetch_article
from dana.embed import load_model
from dana.judge import is_idk
from dana.llm import load_config, make_client
from dana.rag import answer_with_tools
from dana.search_pg import DSN, search


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(dotenv_path=ROOT / ".env")

    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/offtopic_questions.json")
    ap.add_argument("-k", type=int, default=3)
    ap.add_argument("--output", required=True)
    a = ap.parse_args()

    out_path = ROOT / a.output
    if out_path.exists():
        raise SystemExit(f"فایل وجود دارد و بازنویسی نمی‌شود: {out_path}")

    with open(ROOT / a.input, encoding="utf-8") as f:
        questions = json.load(f)

    config = load_config()
    client = make_client(config)
    model = load_model()

    rows = []
    with psycopg.connect(DSN) as conn:
        register_vector(conn)

        def search_fn(question, k):
            return search(model, conn, question, k)

        for q in questions:
            res = answer_with_tools(  # همان مسیری که رابط استفاده می‌کند
                q["question"], search_fn, client, config.model, k=a.k,
                article_fn=lambda pid: fetch_article(conn, pid),
            )
            row = {
                "id": q["id"],
                "group": q["group"],
                "question": q["question"],
                "answer": res.answer,
                "idk": is_idk(res.answer),
                "titles": [s.title for s in res.sources],
                "tools": [step.name for step in res.agent.steps],
            }
            rows.append(row)
            mark = "نمی‌دانم" if row["idk"] else "جواب داد"
            print(f"[{q['group']}{q['id']}] {mark} | {q['question']}")
            print(f"     جواب: {res.answer}")
            print(f"     منبع‌ها: {row['titles']}")

    out_path.parent.mkdir(exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

    print()
    for g in ("A", "B"):
        sub = [r for r in rows if r["group"] == g]
        print(f"گروه {g}: «نمی‌دانم» {sum(r['idk'] for r in sub)} از {len(sub)}")
    print("ذخیره شد:", out_path)


if __name__ == "__main__":
    main()