
from types import SimpleNamespace

from dana import rewrite


def test_without_history_returns_original_question(monkeypatch):
    def fake_generate(*args, **kwargs):
        raise AssertionError("نباید بدون تاریخچه به مدل درخواست بفرستد")

    monkeypatch.setattr(rewrite, "generate", fake_generate)

    question = "حافظ کی به دنیا اومد؟"

    result = rewrite.rewrite_question(
        question, [], client=None, model="fake-model"
    )

    assert result == question


def test_rewrite_uses_conversation_history(monkeypatch):
    captured = {}

    def fake_generate(prompt, client, model):
        captured["prompt"] = prompt
        return SimpleNamespace(answer="وفات حافظ کی بود؟")

    monkeypatch.setattr(rewrite, "generate", fake_generate)

    history = [
        {"role": "user", "content": "حافظ کی بود؟"},
        {"role": "assistant", "content": "حافظ شاعر ایرانی بود."},
    ]

    result = rewrite.rewrite_question(
        "وفات او کی بود؟", history, client=None, model="fake-model"
    )

    assert result == "وفات حافظ کی بود؟"
    assert "کاربر: حافظ کی بود؟" in captured["prompt"]
    assert "دستیار: حافظ شاعر ایرانی بود." in captured["prompt"]
    assert "سؤال آخر: وفات او کی بود؟" in captured["prompt"]


def test_only_last_six_history_messages_are_used(monkeypatch):
    captured = {}

    def fake_generate(prompt, client, model):
        captured["prompt"] = prompt
        return SimpleNamespace(answer="سؤال بازنویسی‌شده")

    monkeypatch.setattr(rewrite, "generate", fake_generate)

    history = [
        {"role": "user", "content": f"پیام شماره {i}"}
        for i in range(10)
    ]

    rewrite.rewrite_question(
        "این چیه؟", history, client=None, model="fake-model"
    )

    assert "پیام شماره 0" not in captured["prompt"]
    assert "پیام شماره 3" not in captured["prompt"]
    assert "پیام شماره 4" in captured["prompt"]
    assert "پیام شماره 9" in captured["prompt"]


def test_empty_model_response_returns_original_question(monkeypatch):
    monkeypatch.setattr(
        rewrite,
        "generate",
        lambda *args, **kwargs: SimpleNamespace(answer="   "),
    )

    question = "وفاتش؟"

    result = rewrite.rewrite_question(
        question,
        [{"role": "user", "content": "حافظ شاعر ایرانی بود."}],
        client=None,
        model="fake-model",
    )

    assert result == question


def test_too_long_model_response_returns_original_question(monkeypatch):
    monkeypatch.setattr(
        rewrite,
        "generate",
        lambda *args, **kwargs: SimpleNamespace(answer="الف" * 301),
    )

    question = "وفاتش؟"

    result = rewrite.rewrite_question(
        question,
        [{"role": "user", "content": "حافظ شاعر ایرانی بود."}],
        client=None,
        model="fake-model",
    )

    assert result == question
def test_rewrite_with_multiple_people(monkeypatch):
    captured = {}

    def fake_generate(prompt, client, model):
        captured["prompt"] = prompt
        return SimpleNamespace(answer="وفات حافظ کی بود؟")

    monkeypatch.setattr(rewrite, "generate", fake_generate)

    history = [
        {"role": "user", "content": "حافظ کی بود؟"},
        {"role": "assistant", "content": "حافظ شاعر ایرانی بود."},
        {"role": "user", "content": "سعدی کی بود؟"},
        {"role": "assistant", "content": "سعدی هم شاعر ایرانی بود."},
        {"role": "user", "content": "حافظ کجا زندگی می‌کرد؟"},
        {"role": "assistant", "content": "حافظ در شیراز زندگی می‌کرد."},
    ]

    result = rewrite.rewrite_question(
        "وفات او کی بود؟", history, client=None, model="fake-model"
    )

    assert result == "وفات حافظ کی بود؟"
    assert "سعدی" in captured["prompt"]
    assert "حافظ" in captured["prompt"]