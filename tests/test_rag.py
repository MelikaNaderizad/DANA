"""تست ماژول rag بدون دیتابیس و شبکه: جست‌وجوگر و client جعلی."""

from types import SimpleNamespace

from dana.rag import answer_question

# خروجی جعلی search: (id, title, text, best, n_hits, best_sentence)
RESULTS = [
    (1972, "رواندا", "رواندا کشوری در شرق آفریقا است. پایتخت آن کیگالی است.", 0.87, 2, "پایتخت آن کیگالی است."),
    (845, "کاسپین", "دریای خزر بزرگ‌ترین دریاچه‌ی جهان است.", 0.79, 1, "دریای خزر ..."),
]


def _fake_search(calls):
    def search_fn(question, k):
        calls.append((question, k))
        return RESULTS

    return search_fn


def _fake_client(answer, sent_prompts):
    """client جعلی که prompt دریافتی را ذخیره می‌کند."""

    def create(**kwargs):
        sent_prompts.append(kwargs["messages"][0]["content"])
        return SimpleNamespace(
            model="fake-model",
            choices=[SimpleNamespace(message=SimpleNamespace(content=answer))],
            usage=SimpleNamespace(prompt_tokens=100, completion_tokens=5),
        )

    completions = SimpleNamespace(create=create)
    return SimpleNamespace(chat=SimpleNamespace(completions=completions))


def test_sources_numbered_with_id_and_title():
    client = _fake_client("کیگالی [1]", [])
    result = answer_question("پایتخت رواندا کجاست؟", _fake_search([]), client, "m1")
    assert [s.number for s in result.sources] == [1, 2]
    assert [s.parent_id for s in result.sources] == [1972, 845]
    assert [s.title for s in result.sources] == ["رواندا", "کاسپین"]


def test_prompt_sent_to_llm_has_question_and_texts():
    sent = []
    client = _fake_client("کیگالی [1]", sent)
    answer_question("پایتخت رواندا کجاست؟", _fake_search([]), client, "m1")
    assert len(sent) == 1
    assert "سؤال: پایتخت رواندا کجاست؟" in sent[0]
    assert "[1] رواندا: رواندا کشوری در شرق آفریقا است." in sent[0]
    assert "[2] کاسپین: دریای خزر" in sent[0]


def test_answer_usage_and_k_are_passed_through():
    calls = []
    client = _fake_client("کیگالی [1]", [])
    result = answer_question("سؤال؟", _fake_search(calls), client, "m1", k=3)
    assert calls == [("سؤال؟", 3)]
    assert result.answer == "کیگالی [1]"
    assert result.llm.prompt_tokens == 100
    assert result.llm.completion_tokens == 5