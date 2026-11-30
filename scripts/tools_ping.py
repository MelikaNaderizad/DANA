"""آزمایش کوچک: آیا API ما tool calling را پشتیبانی می‌کند؟"""

import json

from dotenv import load_dotenv

from dana.llm import load_config, make_client

# توضیح یک ابزار برای مدل: اسم، کار و پارامترها
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "یک عبارت ریاضی ساده را حساب می‌کند.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "مثلاً 123*45"}
                },
                "required": ["expression"],
            },
        },
    }
]


def main() -> None:
    load_dotenv()
    config = load_config()
    client = make_client(config)
    messages = [{"role": "user", "content": "۱۲۳ ضربدر ۴۵ چند می‌شود؟"}]

    # تماس اول: مدل باید ابزار بخواهد
    first = client.chat.completions.create(
        model=config.model, messages=messages, tools=TOOLS
    )
    msg = first.choices[0].message
    print("content:", msg.content)
    print("tool_calls:", msg.tool_calls)
    if not msg.tool_calls:
        print("مدل ابزار نخواست.")
        return

    call = msg.tool_calls[0]
    args = json.loads(call.function.arguments)  # آرگومان‌ها به‌شکل متن JSON می‌آیند
    print("name:", call.function.name, "| args:", args)

    # فقط برای این آزمایش جواب را دستی می‌دهیم (ماشین‌حساب واقعی بعداً امن نوشته می‌شود)
    result = "5535"

    # تماس دوم: سؤال + درخواست ابزار مدل + نتیجه‌ی ابزار
    messages.append(msg)
    messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    second = client.chat.completions.create(
        model=config.model, messages=messages, tools=TOOLS
    )
    print("final:", second.choices[0].message.content)


if __name__ == "__main__":
    main()