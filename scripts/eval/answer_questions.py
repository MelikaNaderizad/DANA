import argparse
import json

import psycopg
from pgvector.psycopg import register_vector

from dana.config import ROOT
from dana.embed import load_model
from dana.evaluation import find_expected_rank
from dana.search_pg import DSN, search


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/questions_sample.json")
    ap.add_argument("--output", default="reports/answers_sample.json")
    ap.add_argument("-k", type=int, default=3)
    a = ap.parse_args()

    in_path = ROOT / a.input
    out_path = ROOT / a.output

    with open(in_path, encoding="utf-8") as f:
        questions = json.load(f)

    model = load_model()
    answers = []
    with psycopg.connect(DSN) as conn:
        register_vector(conn)
        for item in questions:
            entry = {"id": item["id"], "question": item["question"]}
            try:
                rows = search(model, conn, item["question"], k=a.k)
                entry["results"] = [
                    {
                        "rank": rank,
                        "score": float(best),
                        "title": title,
                        "parent_id": pid,
                        "n_hits": n,
                        "best_sentence": sent,
                        "parent_text": text,
                    }
                    for rank, (pid, title, text, best, n, sent) in enumerate(rows, 1)
                ]
                expected = item.get("expected")
                if expected:
                    rank = find_expected_rank(expected, entry["results"])
                    entry["expected_rank"] = rank
                    entry["expected_found"] = rank is not None
            except Exception as e:
                conn.rollback()
                entry["error"] = str(e)
            answers.append(entry)

    out_path.parent.mkdir(exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(answers, f, ensure_ascii=False, indent=2)

    checked = [e for e in answers if "expected_found" in e]
    if checked:
        hits = sum(e["expected_found"] for e in checked)
        print(f"expected_found: {hits}/{len(checked)}")
    print("ذخیره شد:", out_path)


if __name__ == "__main__":
    main()