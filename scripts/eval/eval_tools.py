"""سنجش درست‌صدازدن ابزارها در مسیر answer_with_tools.

اجرا: python scripts/eval/eval_tools.py
"""
import json
import sys

import psycopg
from dotenv import load_dotenv
from openai import OpenAIError
from pgvector.psycopg import register_vector

from dana.config import ROOT
from dana.embed import load_model
from dana.llm import load_config, make_client
from dana.rag import answer_with_tools
from dana.search_pg import DSN, search

# tool: ابزاری که باید صدا زده شود (None = هیچ ابزاری نباید صدا زده شود)
# calendar: تقویمی که باید به years_between داده شود (اختیاری)
# contains: متنی که باید در جواب باشد (اختیاری)
CASES = [
    {"q": "۱۲۳ ضرب در ۴۵ چند می‌شود؟", "tool": "calculator", "contains": "5535"},
    {"q": "۲ به توان ۱۰ چند است؟", "tool": "calculator", "contains": "1024"},
    {"q": "سال ۱۴۰۰ شمسی چه سالی در تقویم میلادی است؟", "tool": "date_convert", "contains": "2021"},
    {"q": "سال ۷۲۷ هجری قمری چه سالی در تقویم میلادی است؟", "tool": "date_convert", "contains": "1326"},
    {"q": "از تولد حافظ چند سال گذشته است؟", "tool": "years_between", "calendar": "islamic"},
    {"q": "پایتخت ژاپن کجاست؟", "tool": None},
    {"q": "حافظ اهل کجا بود؟", "tool": None},
    {"q": "سلام", "tool": None},
]

DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def check(case, result):
    used = [s.name for s in result.agent.steps]
    if case["tool"] is None:
        tool_ok = not used
    else:
        tool_ok = case["tool"] in used

    calendar_ok = None
    if "calendar" in case:
        calendar_ok = False
        for s in result.agent.steps:
            if s.name == "years_between":
                args = json.loads(s.arguments)
                calendar_ok = args.get("calendar") == case["calendar"]

    contains_ok = None
    if "contains" in case:
        contains_ok = case["contains"] in result.answer.translate(DIGITS)

    return used, tool_ok, calendar_ok, contains_ok


def mark(value):
    return "-" if value is None else ("✓" if value else "✗")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(dotenv_path=ROOT / ".env")
    config = load_config()
    client = make_client(config)
    model = load_model()

    counts = {"tool": [0, 0], "calendar": [0, 0], "contains": [0, 0]}

    with psycopg.connect(DSN) as conn:
        register_vector(conn)
        for case in CASES:
            try:
                result = answer_with_tools(
                    case["q"], lambda q, k: search(model, conn, q, k),
                    client, config.model, k=3,
                )
            except OpenAIError as error:
                print(f"خطا برای «{case['q']}»: {error}")
                continue

            used, tool_ok, calendar_ok, contains_ok = check(case, result)
            for key, value in (("tool", tool_ok), ("calendar", calendar_ok), ("contains", contains_ok)):
                if value is not None:
                    counts[key][1] += 1
                    counts[key][0] += value

            print(f"ابزار {mark(tool_ok)} تقویم {mark(calendar_ok)} جواب {mark(contains_ok)} | {case['q']}")
            print(f"    ابزارهای صدازده‌شده: {used or 'هیچ'}")
            print(f"    جواب: {result.answer[:150]}")

    print()
    for key, (good, total) in counts.items():
        print(f"{key}: {good}/{total}")


if __name__ == "__main__":
    main()