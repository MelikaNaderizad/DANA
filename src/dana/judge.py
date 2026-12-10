"""داوری جواب با LLM: آیا جواب فقط از متن منبع‌ها آمده است؟"""
from dana.llm import generate

FAITHFUL_PROMPT = """متن‌های منبع:
{context}

سؤال: {question}
پاسخ دستیار: {answer}

آیا همه‌ی ادعاهای پاسخ دستیار از متن‌های منبع پشتیبانی می‌شوند؟ دانش خودت را به حساب نیاور.
فقط بنویس: بله یا خیر"""


def is_idk(answer: str) -> bool:
    compact = answer.replace("\u200c", "").replace(" ", "")
    return "نمیدانم" in compact and len(compact) < 40


def is_faithful(question: str, answer: str, texts: list[str], client, model: str) -> bool:
    prompt = FAITHFUL_PROMPT.format(
        context="\n\n".join(texts), question=question, answer=answer
    )
    return generate(prompt, client, model).answer.strip().startswith("بله")