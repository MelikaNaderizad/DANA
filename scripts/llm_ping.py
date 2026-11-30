"""تست اتصال به LLM: یک سؤال کوتاه می‌فرستد و model/answer/usage/seconds را چاپ می‌کند."""

import os
import time

from openai import OpenAI


def main() -> None:
    # سه متغیر محیطی؛ اگر نباشند KeyError می‌گیریم و می‌فهمیم کدام تنظیم نشده
    base_url = os.environ["LLM_BASE_URL"]
    api_key = os.environ["LLM_API_KEY"]
    model = os.environ["LLM_MODEL"]

    client = OpenAI(base_url=base_url, api_key=api_key)

    start = time.perf_counter()
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "پایتخت ایران کجاست؟ کوتاه جواب بده."}],
    )
    seconds = time.perf_counter() - start

    print("model:", response.model)
    print("answer:", response.choices[0].message.content)
    print("usage:", response.usage)
    print(f"seconds: {seconds:.2f}")


if __name__ == "__main__":
    main()