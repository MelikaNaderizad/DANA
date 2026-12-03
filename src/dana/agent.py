"""حلقه‌ی agent: مدل ابزار می‌خواهد ← ما اجرا می‌کنیم ← نتیجه را برمی‌گردانیم ← تکرار.

این ماژول به دیتابیس وصل نمی‌شود؛ ابزارها (tools و handlers) و client از بیرون می‌آیند.
"""

import json
import time
from dataclasses import dataclass

AGENT_INSTRUCTION = (
    "تو «دانا»، دستیار فارسی‌زبان هستی. برای هر محاسبه و هر تبدیل یا فاصله‌ی تاریخ "
    "از ابزارها استفاده کن و خودت حساب نکن. اگر ابزار خطا داد، ورودی را اصلاح کن. "
    "جواب نهایی را کوتاه و به فارسی بنویس."
)
# دستور نسخه‌ی دانشی (آزمایش‌نشده): فقط از روی خروجی ابزارها، با شماره‌ی منبع
AGENT_KNOWLEDGE_INSTRUCTION = AGENT_INSTRUCTION + (
    " هر سؤالی که درباره‌ی افراد، رویدادها، مکان‌ها، تاریخ‌ها یا عددهای واقعی است، "
    "اول با ابزار search جست‌وجو کن؛ حتی اگر فکر می‌کنی جواب را می‌دانی، و حتی اگر بعدش "
    "فقط به ابزار حساب یا تاریخ نیاز باشد. هیچ تاریخ یا عدد واقعی را از حافظه‌ی خودت به "
    "ابزارها نده؛ فقط از متن‌هایی که search برمی‌گرداند بگیر. جواب را فقط از روی همین "
    "متن‌ها بنویس و کنار هر ادعا شماره‌ی منبع را به شکل [n] بگذار. اگر متن‌ها چیزی را "
    "که پرسیده شده نمی‌گویند، بگو «نمی‌دانم». اگر منبع درباره‌ی یک عدد یا تاریخ مطمئن "
    "نیست یا چند نظر می‌دهد، همان عدم قطعیت را در جواب نگه دار و عدد قطعی نساز."
    " ترتیب کار برای سؤال‌های تاریخی همیشه این است: اول search؛ بعد از متن‌های "
    "برگشتی، تاریخ را همراه نوع تقویمش بخوان (قمری یا هجری قمری ← islamic، "
    "شمسی یا هجری شمسی ← persian، میلادی ← gregorian)؛ آخر با همان تاریخ و "
    "calendar ابزار years_between را صدا بزن. قبل از search هیچ ابزار تاریخی را "
    "صدا نزن. اگر متن‌ها نوع تقویم را نگفتند، حدس نزن و بگو «نمی‌دانم»."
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