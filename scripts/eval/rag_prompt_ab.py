"""آزمایش: دستور نرم‌تر (اجازه‌ی استنباط از متن) روی همان نمونه‌ی rag_sample.

اجرا: python scripts/eval/rag_prompt_ab.py -n 50 --seed 1 --output reports/rag_soft_n50_seed1.json
"""
import argparse
import json
import random
import sys

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

import dana.rag as rag_module
from dana.config import ROOT
from dana.embed import load_model
from dana.llm import load_config, make_client
from dana.preprocess import normalize_text
from dana.search_pg import DSN, search

# دستور آزمایشی (فرضیه): استنباط از ترکیب چند جمله‌ی متن مجاز است
SOFT_INSTRUCTION = (
    "فقط از متن‌های زیر جواب بده و شماره‌ی منبع را کنار جواب بنویس. "
    "اگر جواب مستقیم در یک جمله نیست، می‌توانی چند جمله‌ی متن‌ها را کنار هم بگذاری "
    "و نتیجه بگیری؛ ضمیرها را به اسم مربوطه برگردان. "
    "فقط اگر حتی با ترکیب متن‌ها هم جواب به‌دست نمی‌آید، بگو «نمی‌دانم»."
)


def soft_build_prompt(question, sources):
    lines = [SOFT_INSTRUCTION, ""]
    for number, (title, text) in enumerate(sources, start=1):
        lines.append(f"[{number}] {title}: {text}")
    lines.append("")
    lines.append(f"سؤال: {question}")
    return "\n".join(lines)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(dotenv_path=ROOT / ".env")

    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=50)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("-k", type=int, default=3)
    ap.add_argument("--output", required=True)
    a = ap.parse_args()

    out_path = ROOT / a.output
    if out_path.exists():
        raise SystemExit(f"فایل وجود دارد و بازنویسی نمی‌شود: {out_path}")

    with open(ROOT / "data/raw/test.json", encoding="utf-8") as f:
        data = json.load(f)
    questions = [q for art in data["data"] for p in art["paragraphs"] for q in p["qas"]]
    picked = random.Random(a.seed).sample(questions, a.n)

    # فقط در زمان اجرای همین اسکریپت، prompt آزمایشی جایگزین می‌شود
    rag_module.build_prompt = soft_build_prompt

    config = load_config()
    client = make_client(config)
    model = load_model()

    rows = []
    with psycopg.connect(DSN) as conn:
        register_vector(conn)
        texts = {}

        def search_fn(question, k):
            res = search(model, conn, question, k)
            for pid, _title, text, *_ in res:
                texts[pid] = text
            return res

        for q in picked:
            golds = [normalize_text(x["text"]) for x in q["answers"]]
            res = rag_module.answer_question(q["question"], search_fn, client, config.model, k=a.k)
            ctx = " ".join(normalize_text(texts[s.parent_id]) for s in res.sources)
            ans = normalize_text(res.answer)
            rows.append(
                {
                    "id": q["id"],
                    "question": q["question"],
                    "gold": [x["text"] for x in q["answers"]],
                    "answer": res.answer,
                    "model": res.llm.model,
                    "parent_ids": [s.parent_id for s in res.sources],
                    "in_context": any(g in ctx for g in golds),
                    "in_answer": any(g in ans for g in golds),
                    "prompt_tokens": res.llm.prompt_tokens,
                    "completion_tokens": res.llm.completion_tokens,
                    "seconds": res.llm.seconds,
                }
            )

    out_path.parent.mkdir(exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

    print(f"n={len(rows)}")
    print("مدل‌های دیده‌شده:", sorted({r["model"] for r in rows}))
    print("جواب طلایی در متن ۳ parent:", sum(r["in_context"] for r in rows))
    print("جواب طلایی در جواب LLM (خام):", sum(r["in_answer"] for r in rows))
    print("در متن بود ولی در جواب نبود (ب):", sum(r["in_context"] and not r["in_answer"] for r in rows))
    print("در متن نبود (الف):", sum(not r["in_context"] for r in rows))
    print("جواب «نمی‌دانم»:", sum("نمی‌دانم" in r["answer"] for r in rows))
    print("ذخیره شد:", out_path)


if __name__ == "__main__":
    main()