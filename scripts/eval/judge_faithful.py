import json
import sys

import psycopg
from dotenv import load_dotenv

from dana.config import ROOT
from dana.judge import is_faithful, is_idk
from dana.llm import load_config, make_client
from dana.search_pg import DSN


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(ROOT / ".env")
    config = load_config()
    client = make_client(config)

    rows = json.loads((ROOT / sys.argv[1]).read_text(encoding="utf-8"))
    answered = [r for r in rows if not is_idk(r["answer"])]
    print("نمی‌دانم (کنار گذاشته شد):", len(rows) - len(answered))
    if len(sys.argv) > 2:
        answered = answered[: int(sys.argv[2])]

    faithful = 0
    with psycopg.connect(DSN) as conn:
        for r in answered:
            found = conn.execute(
                "SELECT text FROM parents WHERE id = ANY(%s)", (r["parent_ids"],)
            ).fetchall()
            texts = [row[0] for row in found]
            ok = is_faithful(r["question"], r["answer"], texts, client, config.model)
            faithful += ok
            if not ok:
                print("خیر |", r["question"], "|", r["answer"], "\n")

    print(f"وفادار: {faithful} از {len(answered)}")


if __name__ == "__main__":
    main()