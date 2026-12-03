"""تست agent: حلقه‌ی ابزار با client جعلی (بدون شبکه و توکن)."""

import json
from types import SimpleNamespace as NS

from dana.agent import run_agent, run_tool
from dana.tool_specs import PURE_HANDLERS, PURE_TOOL_SPECS


# ---------- ابزارهای ساختگی برای ساخت پاسخ‌های مدل ----------

def make_response(content=None, tool_calls=None):
    """شبیه پاسخ API: .model و .usage و .choices[0].message"""
    message = NS(content=content, tool_calls=tool_calls)
    usage = NS(prompt_tokens=10, completion_tokens=5)
    return NS(model="fake-model", usage=usage, choices=[NS(message=message)])


def make_call(call_id, name, arguments: dict):
    return NS(id=call_id, function=NS(name=name, arguments=json.dumps(arguments)))


class FakeClient:
    """جواب‌ها را به ترتیب می‌دهد و پیام‌های هر تماس را نگه می‌دارد."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.chat = NS(completions=NS(create=self._create))

    def _create(self, model, messages, tools, temperature=None):
        self.requests.append(list(messages))  # عکس لحظه‌ی تماس
        return self.responses.pop(0)


def run(client, question="سؤال", max_steps=5):
    return run_agent(question, client, "m", PURE_TOOL_SPECS, PURE_HANDLERS, max_steps)


# ---------- run_tool ----------

def test_run_tool_number_result():
    assert run_tool("calculator", '{"expression": "2+3"}', PURE_HANDLERS) == "5"


def test_run_tool_dict_result_is_json():
    out = run_tool(
        "date_convert",
        '{"year": 1400, "from_calendar": "persian", "to_calendar": "gregorian", "month": 1, "day": 1}',
        PURE_HANDLERS,
    )
    assert json.loads(out)["year"] == 2021


def test_run_tool_errors_become_text():
    assert run_tool("nope", "{}", PURE_HANDLERS).startswith("خطا")
    assert run_tool("calculator", "not json", PURE_HANDLERS).startswith("خطا")
    assert run_tool("calculator", "{}", PURE_HANDLERS).startswith("خطا")  # آرگومان کم
    assert run_tool("calculator", '{"expression": "1/0"}', PURE_HANDLERS) == "خطا: تقسیم بر صفر"


# ---------- run_agent ----------

def test_no_tool_needed():
    client = FakeClient([make_response(content="تهران")])
    result = run(client)
    assert result.answer == "تهران"
    assert result.steps == []
    assert result.llm_calls == 1
    assert result.hit_step_limit is False


def test_one_tool_then_answer():
    client = FakeClient([
        make_response(tool_calls=[make_call("c1", "calculator", {"expression": "123*45"})]),
        make_response(content="۵۵۳۵ است"),
    ])
    result = run(client)
    assert result.answer == "۵۵۳۵ است"
    assert [(s.name, s.result) for s in result.steps] == [("calculator", "5535")]
    assert result.llm_calls == 2
    assert result.prompt_tokens == 20 and result.completion_tokens == 10  # جمع دو تماس
    # نتیجه‌ی ابزار با همان id به تماس دوم رسیده
    assert client.requests[1][-1] == {"role": "tool", "tool_call_id": "c1", "content": "5535"}


def test_two_tools_in_sequence():
    client = FakeClient([
        make_response(tool_calls=[make_call("c1", "date_convert",
                      {"year": 720, "from_calendar": "islamic", "to_calendar": "gregorian"})]),
        make_response(tool_calls=[make_call("c2", "years_between", {"start": "1320", "end": "2026"})]),
        make_response(content="حدود ۷۰۶ سال"),
    ])
    result = run(client)
    assert [s.name for s in result.steps] == ["date_convert", "years_between"]
    assert result.steps[1].result == "706"
    assert result.llm_calls == 3


def test_parallel_calls_each_get_a_tool_message():
    client = FakeClient([
        make_response(tool_calls=[
            make_call("a", "calculator", {"expression": "1+1"}),
            make_call("b", "calculator", {"expression": "2+2"}),
        ]),
        make_response(content="۲ و ۴"),
    ])
    run(client)
    tool_messages = [m for m in client.requests[1] if isinstance(m, dict) and m["role"] == "tool"]
    assert [(m["tool_call_id"], m["content"]) for m in tool_messages] == [("a", "2"), ("b", "4")]


def test_tool_error_goes_back_to_model_and_loop_continues():
    client = FakeClient([
        make_response(tool_calls=[make_call("c1", "calculator", {"expression": "1/0"})]),
        make_response(content="تقسیم بر صفر ممکن نیست"),
    ])
    result = run(client)
    assert result.steps[0].result.startswith("خطا")
    assert result.answer == "تقسیم بر صفر ممکن نیست"


def test_step_limit_stops_the_loop():
    endless = [make_response(tool_calls=[make_call(f"c{i}", "calculator", {"expression": "1+1"})])
               for i in range(5)]
    result = run(FakeClient(endless), max_steps=2)
    assert result.hit_step_limit is True
    assert result.llm_calls == 2
    assert result.answer == ""