"""تست ماژول llm بدون شبکه: با client جعلی."""

from types import SimpleNamespace

import pytest

from dana.llm import LLMConfig, generate, load_config


def _fake_client(answer, usage):
    """client جعلی که شکل جواب OpenAI را تقلید می‌کند."""
    response = SimpleNamespace(
        model="fake-model",
        choices=[SimpleNamespace(message=SimpleNamespace(content=answer))],
        usage=usage,
    )
    create = lambda **kwargs: response
    completions = SimpleNamespace(create=create)
    return SimpleNamespace(chat=SimpleNamespace(completions=completions))


def test_load_config_reads_three_variables(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://example/v1")
    monkeypatch.setenv("LLM_API_KEY", "secret")
    monkeypatch.setenv("LLM_MODEL", "m1")
    config = load_config()
    assert config == LLMConfig(base_url="http://example/v1", api_key="secret", model="m1")


def test_load_config_names_missing_variable(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://example/v1")
    monkeypatch.setenv("LLM_API_KEY", "secret")
    monkeypatch.delenv("LLM_MODEL", raising=False)
    with pytest.raises(RuntimeError, match="LLM_MODEL"):
        load_config()


def test_generate_returns_answer_and_usage():
    usage = SimpleNamespace(prompt_tokens=25, completion_tokens=2)
    client = _fake_client("تهران", usage)
    result = generate("سؤال", client, "m1")
    assert result.answer == "تهران"
    assert result.model == "fake-model"
    assert result.prompt_tokens == 25
    assert result.completion_tokens == 2
    assert result.seconds >= 0


def test_generate_handles_missing_usage():
    client = _fake_client("جواب", None)
    result = generate("سؤال", client, "m1")
    assert result.prompt_tokens is None
    assert result.completion_tokens is None