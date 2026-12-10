import json
import re

import psycopg
from dotenv import load_dotenv

from dana.config import ROOT
from dana.judge import is_faithful, is_idk
from dana.llm import load_config, make_client
from dana.search_pg import DSN

load_dotenv(ROOT / ".env")
config = load_config()
client = make_client(config)

rows = json.loads((ROOT / "reports/train_agent_n200.json").read_text(encoding="utf-8"))
rows = [r for r in rows if not is_idk(r["answer"])]


def change_numbers(text):  # شماره‌ی منبع [n] دست نمی‌خورد
    return re.sub(r"(?<![\[\d])\d+(?![\]\d])", lambda m: str(int(m.group()) + 7), text)


swapped = [(r, rows[(i + 1) % len(rows)]["answer"]) for i, r in enumerate(rows[:30])]
numbers = [(r, change_numbers(r["answer"])) for r in rows
           if change_numbers(r["answer"]) != r["answer"]][:30]

with psycopg.connect(DSN) as conn:
    for name, cases in (("swapped", swapped), ("numbers", numbers)):
        caught = 0
        for r, wrong in cases:
            found = conn.execute(
                "SELECT text FROM parents WHERE id = ANY(%s)", (r["parent_ids"],)
            ).fetchall()
            texts = [row[0] for row in found]
            caught += not is_faithful(r["question"], wrong, texts, client, config.model)
        print(f"{name}: {caught} / {len(cases)}")