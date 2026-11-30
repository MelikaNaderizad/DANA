"""تست ماژول prompt: قالب ثابت و شماره‌گذاری منبع‌ها."""

from dana.prompt import INSTRUCTION, build_prompt

SOURCES = [
    ("رواندا", "رواندا کشوری در شرق آفریقا است."),
    ("کاسپین", "دریای خزر بزرگ‌ترین دریاچه‌ی جهان است."),
]


def test_prompt_contains_instruction():
    prompt = build_prompt("سؤال؟", SOURCES)
    assert prompt.startswith(INSTRUCTION)


def test_sources_numbered_from_one_in_order():
    prompt = build_prompt("سؤال؟", SOURCES)
    assert "[1] رواندا: رواندا کشوری در شرق آفریقا است." in prompt
    assert "[2] کاسپین: دریای خزر بزرگ‌ترین دریاچه‌ی جهان است." in prompt
    assert prompt.index("[1]") < prompt.index("[2]")


def test_question_is_last_line():
    prompt = build_prompt("پایتخت رواندا کجاست؟", SOURCES)
    assert prompt.splitlines()[-1] == "سؤال: پایتخت رواندا کجاست؟"