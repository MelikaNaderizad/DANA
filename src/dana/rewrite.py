"""بازنویسی سؤال دنباله‌دار به یک سؤال مستقل، قبل از جست‌وجو."""
from dana.llm import generate

MAX_HISTORY_MESSAGES = 6  # سه نوبت آخر (هر نوبت = یک سؤال و یک جواب)

REWRITE_INSTRUCTION = (
    "گفت‌وگوی زیر را بخوان و سؤال آخر کاربر را طوری بازنویسی کن که بدون گفت‌وگو هم کامل و قابل فهم باشد: "
    "ضمیرها و ارجاع‌ها (مثل او، آن، این) را با اسم مشخص جایگزین کن. "
    "اگر سؤال از قبل مستقل است، دقیقاً همان را برگردان. "
    "فقط خود سؤال بازنویسی‌شده را بنویس، بدون توضیح و بدون جواب دادن."
)


def rewrite_question(question: str, history: list[dict], client, model: str) -> str:
    """history = [{"role": "user" یا "assistant", "content": "..."}, ...]"""
    if not history:
        return question  # سؤال اول: لازم نیست تماسی به LLM بزنیم

    recent = history[-MAX_HISTORY_MESSAGES:]
    lines = []
    for m in recent:
        who = "کاربر" if m["role"] == "user" else "دستیار"
        lines.append(f"{who}: {m['content']}")

    prompt = (
        f"{REWRITE_INSTRUCTION}\n\nگفت‌وگو:\n" + "\n".join(lines)
        + f"\n\nسؤال آخر: {question}\n\nسؤال بازنویسی‌شده:"
    )
    rewritten = generate(prompt, client, model).answer.strip()

    if not rewritten or len(rewritten) > 300:
        return question  # اگر مدل چیز عجیبی نوشت، همان سؤال اصلی
    return rewritten