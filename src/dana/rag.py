"""چسب RAG: جست‌وجو ← ساخت prompt ← تولید جواب.

این ماژول خودش به دیتابیس و مدل وصل نمی‌شود؛ همه‌چیز از بیرون می‌آید.
"""

from dataclasses import dataclass

from dana.llm import LLMResult, generate
from dana.prompt import build_prompt

from dana.agent import AGENT_INSTRUCTION, AgentResult, run_agent
from dana.db_tools import make_knowledge_handlers
from dana.tool_specs import KNOWLEDGE_TOOL_SPECS, PURE_HANDLERS, PURE_TOOL_SPECS


@dataclass(frozen=True)
class Source:
    """یک منبع که در prompt آمده؛ number همان [1] و [2] داخل prompt است."""

    number: int
    parent_id: int
    title: str
    text: str = ""


@dataclass(frozen=True) #بعد از نوشتن یک شی دیگه نمیتونیم فیلدهاشو تغییر بدیم(frozen)
class RagAnswer:
    """نتیجه‌ی کامل یک پرسش: جواب، منبع‌ها و اطلاعات تماس با LLM."""

    answer: str
    sources: list[Source]
    llm: LLMResult


def answer_question(question: str, search_fn, client, llm_model: str, k: int = 3) -> RagAnswer:
    """سؤال را با RAG جواب می‌دهد.

    search_fn(question, k) باید لیستی از (id, title, text, best, n_hits, best_sentence) بدهد.
    """
    results = search_fn(question, k)

    prompt_sources = [(title, text) for _pid, title, text, _best, _n, _sent in results]
    sources = [
        Source(number=i, parent_id=row[0], title=row[1])
        for i, row in enumerate(results, start=1)
    ]
    prompt = build_prompt(question, prompt_sources)
    llm_result = generate(prompt, client, llm_model)
    return RagAnswer(answer=llm_result.answer, sources=sources, llm=llm_result)
@dataclass(frozen=True)
class RagAgentAnswer:
    """جواب RAG همراه با ابزارها: جواب، منبع‌ها و نتیجه‌ی کامل agent."""

    answer: str
    sources: list[Source]
    agent: AgentResult


TOOL_RULE = (
    "اگر برای جواب از ابزار (ماشین‌حساب یا تاریخ) استفاده کردی، خروجی ابزار هم مثل متن منبع معتبر است: "
    "حتی اگر متن‌ها به سؤال ربطی ندارند، جواب را از خروجی ابزار بنویس و «نمی‌دانم» نگو، "
    "و برای عددی که ابزار حساب کرده شماره‌ی منبع نگذار. "
    "فقط وقتی «نمی‌دانم» بگو که نه متن‌ها و نه ابزارها جواب را ندارند."
)

ARTICLE_RULE = (
    "اگر متن‌ها درباره‌ی موضوع سؤال هستند ولی کافی نیستند، یا کاربر خلاصه یا متن کامل مقاله را خواست، "
    "پیش از گفتن «نمی‌دانم» ابزار article_get را با parent_id همان منبع صدا بزن. "
    "خروجی آن هم منبع است و شماره‌ی خودش را دارد."
)


def answer_with_tools(question: str, search_fn, client, llm_model: str, k: int = 10,
                      article_fn=None) -> RagAgentAnswer:
    """اول همیشه جست‌وجو، بعد مدل با ابزارهای تاریخ و حساب جواب می‌دهد."""
    results = search_fn(question, k)

    tools, handlers, rule = PURE_TOOL_SPECS, PURE_HANDLERS, TOOL_RULE
    entries = [
        {"n": i, "parent_id": row[0], "title": row[1], "text": row[2]}
        for i, row in enumerate(results, start=1)
    ]
    prompt_sources = [(e["title"], e["text"]) for e in entries]

    if article_fn is not None:
        # مدل برای صدا زدن article_get باید parent_id هر منبع را ببیند
        prompt_sources = [
            (f'{e["title"]} (parent_id={e["parent_id"]})', e["text"]) for e in entries
        ]
        knowledge = make_knowledge_handlers(search_fn, article_fn, entries)
        handlers = {**PURE_HANDLERS, "article_get": knowledge["article_get"]}
        tools = PURE_TOOL_SPECS + [
            spec for spec in KNOWLEDGE_TOOL_SPECS if spec["function"]["name"] == "article_get"
        ]
        rule = f"{TOOL_RULE} {ARTICLE_RULE}"

    prompt = build_prompt(question, prompt_sources, extra_rule=rule)
    agent = run_agent(
        prompt, client, llm_model, tools, handlers, instruction=AGENT_INSTRUCTION,
    )
    # بعد از اجرای agent، مقاله‌هایی که article_get آورده هم در entries هستند
    sources = [Source(e["n"], e["parent_id"], e["title"], e["text"]) for e in entries]
    return RagAgentAnswer(answer=agent.answer, sources=sources, agent=agent)