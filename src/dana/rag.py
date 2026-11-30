"""چسب RAG: جست‌وجو ← ساخت prompt ← تولید جواب.

این ماژول خودش به دیتابیس و مدل وصل نمی‌شود؛ همه‌چیز از بیرون می‌آید.
"""

from dataclasses import dataclass

from dana.llm import LLMResult, generate
from dana.prompt import build_prompt


@dataclass(frozen=True)
class Source:
    """یک منبع که در prompt آمده؛ number همان [1] و [2] داخل prompt است."""

    number: int
    parent_id: int
    title: str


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