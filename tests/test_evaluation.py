import json

import pytest

from dana.evaluation import find_expected_rank, load_questions, evaluate


def _results(*texts):
    """نتیجه‌ی ساختگی جست‌وجو: رتبه از ۱ شروع می‌شود."""
    return [
        {"rank": i, "parent_id": 100 + i, "parent_text": t}
        for i, t in enumerate(texts, 1)
    ]


# ---------- find_expected_rank ----------

def test_rank_of_first_matching_result():
    results = _results("متن بی‌ربط", "آمودریا مرز بود", "متن دیگر")
    assert find_expected_rank("آمودریا", results) == 2


def test_rank_is_first_match_not_last():
    results = _results("آمودریا اینجاست", "آمودریا اینجا هم هست")
    assert find_expected_rank("آمودریا", results) == 1


def test_rank_none_when_absent():
    assert find_expected_rank("آمودریا", _results("الف", "ب")) is None


def test_any_of_several_answers_counts():
    results = _results("رودخانه آمودریا در آسیای میانه")
    assert find_expected_rank(["جیحون", "رودخانه آمودریا"], results) == 1


def test_empty_answer_is_ignored():
    # جواب خالی نباید با هر متنی تطبیق بخورد
    assert find_expected_rank(["", "  "], _results("هر متنی")) is None


# ---------- load_questions ----------

def _write_squad(path, qas):
    data = {"data": [{"title": "t", "paragraphs": [{"context": "c", "qas": qas}]}]}
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def test_load_questions_flattens_and_collects_answers(tmp_path):
    p = tmp_path / "q.json"
    _write_squad(p, [
        {"id": "a", "question": "س۱", "answers": [{"text": "ج۱"}, {"text": "ج۲"}]},
        {"id": "b", "question": "س۲", "answers": [{"text": "ج۳"}]},
    ])
    qs = load_questions(p)
    assert qs == [
        {"id": "a", "question": "س۱", "expected": ["ج۱", "ج۲"]},
        {"id": "b", "question": "س۲", "expected": ["ج۳"]},
    ]


def test_load_questions_skips_unanswerable(tmp_path):
    p = tmp_path / "q.json"
    _write_squad(p, [
        {"id": "a", "question": "س۱", "answers": []},
        {"id": "b", "question": "س۲", "answers": [{"text": "  "}]},
        {"id": "c", "question": "س۳", "answers": [{"text": "ج"}]},
    ])
    assert [q["id"] for q in load_questions(p)] == ["c"]


# ---------- evaluate ----------

QUESTIONS = [
    {"id": 1, "question": "س۱", "expected": ["الف"]},
    {"id": 2, "question": "س۲", "expected": ["ب"]},
    {"id": 3, "question": "س۳", "expected": ["ج"]},
]


def _fake_search(question, k):
    # س۱ ← رتبه ۱، س۲ ← رتبه ۳، س۳ ← پیدا نشد
    table = {
        "س۱": _results("الف", "x", "y"),
        "س۲": _results("x", "y", "ب"),
        "س۳": _results("x", "y", "z"),
    }
    return table[question][:k]


def test_evaluate_computes_metrics():
    rep = evaluate(_fake_search, QUESTIONS, k=3, ks=(1, 3))
    assert rep["n_evaluated"] == 3 and rep["n_errors"] == 0
    assert rep["metrics"]["Hit@1"] == pytest.approx(1 / 3)
    assert rep["metrics"]["Hit@3"] == pytest.approx(2 / 3)
    assert rep["metrics"]["MRR"] == pytest.approx((1 + 1 / 3 + 0) / 3)
    assert [r["expected_rank"] for r in rep["records"]] == [1, 3, None]


def test_evaluate_reports_average_parent_chars():
    # طول متن نتیجه‌ها: س۱ ← 3+1+1، س۲ ← 1+1+1، س۳ ← 1+1+1  (جمعاً 11 در 9 نتیجه)
    rep = evaluate(_fake_search, QUESTIONS, k=3, ks=(1, 3))
    assert rep["avg_parent_chars"] == pytest.approx(11 / 9)


def test_evaluate_excludes_errors_from_metrics():
    def flaky(question, k):
        if question == "س۲":
            raise RuntimeError("db down")
        return _fake_search(question, k)

    rep = evaluate(flaky, QUESTIONS, k=3, ks=(1, 3))
    assert rep["n_errors"] == 1 and rep["n_evaluated"] == 2
    assert "error" in rep["records"][1]
    # فقط س۱ (رتبه ۱) و س۳ (پیدا نشد) در معیارها هستند
    assert rep["metrics"]["Hit@3"] == pytest.approx(0.5)


def test_evaluate_rejects_ks_deeper_than_search():
    with pytest.raises(ValueError):
        evaluate(_fake_search, QUESTIONS, k=3, ks=(1, 5))