"""اتصال به LLM از طریق API سازگار با OpenAI.

منطق اینجاست؛ اسکریپت‌ها فقط این توابع را صدا می‌زنند.
"""

import os
import time
from dataclasses import dataclass

from openai import OpenAI

# اسم سه متغیر محیطی که تنظیمات اتصال را می‌دهند
ENV_BASE_URL = "LLM_BASE_URL"
ENV_API_KEY = "LLM_API_KEY"
ENV_MODEL = "LLM_MODEL"


@dataclass(frozen=True)
class LLMConfig:
    """تنظیمات اتصال به LLM."""

    base_url: str
    api_key: str
    model: str


@dataclass(frozen=True)
class LLMResult:
    """نتیجه‌ی یک تماس با LLM: جواب، مدل، تعداد توکن‌ها و زمان."""

    answer: str
    model: str
    prompt_tokens: int | None
    completion_tokens: int | None
    seconds: float


def load_config() -> LLMConfig:
    """سه متغیر محیطی را می‌خواند؛ اگر یکی نباشد خطای واضح می‌دهد."""
    values = {}
    missing = []
    for name in (ENV_BASE_URL, ENV_API_KEY, ENV_MODEL):
        value = os.environ.get(name)
        if not value:
            missing.append(name)
        else:
            values[name] = value
    if missing:
        raise RuntimeError("متغیر(های) محیطی تنظیم نشده: " + ", ".join(missing))
    return LLMConfig(
        base_url=values[ENV_BASE_URL],
        api_key=values[ENV_API_KEY],
        model=values[ENV_MODEL],
    )


def make_client(config: LLMConfig) -> OpenAI:
    """client را از روی تنظیمات می‌سازد."""
    return OpenAI(base_url=config.base_url, api_key=config.api_key)


def generate(prompt: str, client, model: str) -> LLMResult:
    """یک prompt می‌فرستد و جواب را همراه usage و زمان برمی‌گرداند."""
    start = time.perf_counter()
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )
    seconds = time.perf_counter() - start

    usage = getattr(response, "usage", None)
    return LLMResult(
        answer=response.choices[0].message.content or "",
        model=response.model,
        prompt_tokens=getattr(usage, "prompt_tokens", None),
        completion_tokens=getattr(usage, "completion_tokens", None),
        seconds=seconds,
    )