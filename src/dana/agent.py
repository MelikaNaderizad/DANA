"""حلقه‌ی agent: مدل ابزار می‌خواهد ← ما اجرا می‌کنیم ← نتیجه را برمی‌گردانیم ← تکرار.

این ماژول به دیتابیس وصل نمی‌شود؛ ابزارها (tools و handlers) و client از بیرون می‌آیند.
"""

import json
import time
from dataclasses import dataclass

AGENT_INSTRUCTION = (
    "تو «دانا»، یک دستیار فارسی‌زبان مبتنی بر RAG هستی. "
    "مهم‌ترین قانون تو این است که فقط و فقط از اطلاعات موجود در متن منابع "
    "بازیابی‌شده در ورودی پاسخ بدهی. "
    "استفاده از دانش عمومی، حافظه داخلی، حدس یا اطلاعاتی که در منابع وجود ندارند "
    "مطلقا ممنوع است؛ حتی اگر از پاسخ مطمئن باشی. "

    "اگر منابع برای پاسخ کافی نیستند، دقیقاً بگو «نمی‌دانم». "
    "اگر منابع با هم تناقض دارند، تناقض و عدم قطعیت را حفظ کن و پاسخ قطعی نساز. "
    "برای هر ادعای دانشی، شماره منبع مربوط را به شکل [n] ذکر کن. "

    "برای محاسبات ریاضی، حتی محاسبات ساده، از ابزار calculator استفاده کن. "
    "برای تبدیل تقویم فقط زمانی از date_convert استفاده کن که کاربر تبدیل تاریخ "
    "را درخواست کرده باشد. "
    "برای محاسبه فاصله یک تاریخ تا امروز فقط زمانی از years_between استفاده کن "
    "که کاربر صریحاً درباره فاصله زمانی یا تعداد سال‌های گذشته سؤال کرده باشد. "

    "تاریخ ورودی ابزارها باید مستقیماً از منابع بازیابی‌شده استخراج شود. "
    "نوع تقویم را از متن منبع تشخیص بده و هرگز حدس نزن. "
    "سال شمسی یا قمری را خودت به میلادی تبدیل نکن. "
    "برای سؤال‌هایی که فقط درباره تاریخ تولد، وفات یا وقوع یک رویداد هستند، "
    "نیازی به محاسبه فاصله تا امروز نیست. "

    "اگر ابزار خطا داد، فقط با استفاده از اطلاعات موجود تلاش کن ورودی را اصلاح کنی. "
    "پاسخ نهایی را کوتاه، دقیق و به فارسی بنویس."
)

@dataclass(frozen=True)
class ToolStep:
    """یک بار اجرای ابزار: اسم، آرگومان‌ها (متن JSON) و نتیجه‌ای که به مدل برگشت."""

    name: str
    arguments: str
    result: str


@dataclass(frozen=True)
class AgentResult:
    """نتیجه‌ی کامل یک سؤال: جواب، مرحله‌های ابزار و هزینه (جمع همه‌ی تماس‌ها)."""

    answer: str
    steps: list[ToolStep]
    model: str
    llm_calls: int
    prompt_tokens: int
    completion_tokens: int
    seconds: float
    hit_step_limit: bool


def run_tool(name: str, arguments: str, handlers: dict) -> str:
    """یک ابزار را اجرا می‌کند و نتیجه را به‌صورت متن برمی‌گرداند.

    خطای ورودی را نمی‌ترکانیم؛ به‌صورت متن به مدل برمی‌گردانیم تا اصلاحش کند.
    """
    handler = handlers.get(name)
    if handler is None:
        return f"خطا: ابزاری به اسم {name} وجود ندارد."
    try:
        result = handler(**json.loads(arguments))
    except (ValueError, TypeError) as error:  # JSONDecodeError هم زیرمجموعه‌ی ValueError است
        return f"خطا: {error}"
    return json.dumps(result, ensure_ascii=False)


def run_agent(
    question: str, client, model: str, tools: list, handlers: dict,
    max_steps: int = 5, instruction: str = AGENT_INSTRUCTION,
) -> AgentResult:
    """سؤال را می‌دهد به مدل و تا وقتی ابزار می‌خواهد اجرا می‌کند؛ حداکثر max_steps تماس."""
    messages = [
        {"role": "system", "content": instruction},
        {"role": "user", "content": question},
    ]
    steps: list[ToolStep] = []
    prompt_tokens = completion_tokens = calls = 0
    answer, hit_limit, model_name = "", True, model
    start = time.perf_counter()

    for _ in range(max_steps):
        response = client.chat.completions.create(
            model=model, messages=messages, tools=tools, temperature=0
        )
        calls += 1
        model_name = response.model
        usage = getattr(response, "usage", None)
        prompt_tokens += getattr(usage, "prompt_tokens", 0) or 0
        completion_tokens += getattr(usage, "completion_tokens", 0) or 0

        message = response.choices[0].message
        if not message.tool_calls:  # ابزار نخواست ← این جواب نهایی است
            answer, hit_limit = message.content or "", False
            break

        messages.append(message)  # درخواست ابزار باید در تاریخچه بماند
        for call in message.tool_calls:  # ممکن است چند درخواست یک‌جا بیاید
            result = run_tool(call.function.name, call.function.arguments, handlers)
            steps.append(ToolStep(call.function.name, call.function.arguments, result))
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": result}
            )

    return AgentResult(
        answer=answer,
        steps=steps,
        model=model_name,
        llm_calls=calls,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        seconds=time.perf_counter() - start,
        hit_step_limit=hit_limit,
    )