"""اجرای agent روی یک سؤال با همه‌ی ابزارها (ماشین‌حساب، تاریخ، جست‌وجو، مقاله).

اجرا: python scripts/demo/agent.py "سؤال من"
نیاز: Docker روشن (دیتابیس) و فایل .env با LLM_BASE_URL و LLM_API_KEY و LLM_MODEL.
"""
import argparse
import sys

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

from dana.agent import AGENT_INSTRUCTION, run_agent

DEMO_INSTRUCTION = AGENT_INSTRUCTION + (
    " برای هر سؤال دانشی اول با ابزار search جست‌وجو کن و فقط از متن‌های برگشتی جواب بده."
)
from dana.config import ROOT
from dana.db_tools import fetch_article, make_knowledge_handlers
from dana.embed import load_model
from dana.llm import load_config, make_client
from dana.search_pg import DSN, search
from dana.tool_specs import KNOWLEDGE_TOOL_SPECS, PURE_HANDLERS, PURE_TOOL_SPECS

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(dotenv_path=ROOT / ".env")

    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    a = ap.parse_args()

    config = load_config()
    client = make_client(config)
    model = load_model()

    with psycopg.connect(DSN) as conn:
        register_vector(conn)
        sources: list = []
        handlers = {
            **PURE_HANDLERS,
            **make_knowledge_handlers(
                lambda q, k: search(model, conn, q, k),
                lambda pid: fetch_article(conn, pid),
                sources,
            ),
        }
        result = run_agent(
            a.query, client, config.model, PURE_TOOL_SPECS + KNOWLEDGE_TOOL_SPECS,
            handlers, instruction=DEMO_INSTRUCTION,
        )

    print("\nجواب:", result.answer)
    print("\nمرحله‌های ابزار:")
    for i, s in enumerate(result.steps, start=1):
        shown = s.result if len(s.result) <= 150 else s.result[:150] + "…"
        print(f"  {i}. {s.name}({s.arguments}) -> {shown}")
    if not result.steps:
        print("  (هیچ ابزاری صدا زده نشد)")
    if result.hit_step_limit:
        print("\n⚠ به سقف تعداد قدم‌ها رسید و جواب نهایی نگرفتیم.")
    print("\nمنبع‌ها:")
    for s in sources:
        print(f"  [{s['n']}] parent={s['parent_id']} | {s['title']}")
    print(
        f"\nمدل: {result.model} | تماس با LLM: {result.llm_calls}"
        f" | توکن ورودی: {result.prompt_tokens} | توکن خروجی: {result.completion_tokens}"
        f" | ثانیه: {result.seconds:.2f}"
    )