import pytest

from dana.comparison import paired_hits, ranks_by_id, summary_row, to_markdown


def _report(label, ranks, avg_chars=100.0):
    records = [{"id": i, "question": "q", "expected_rank": r} for i, r in enumerate(ranks)]
    records.append({"id": 99, "question": "q", "error": "boom"})   # باید نادیده گرفته شود
    return {"label": label, "avg_parent_chars": avg_chars, "records": records}


def test_ranks_by_id_skips_errors():
    assert ranks_by_id(_report("a", [1, None])) == {0: 1, 1: None}


def test_summary_row_recomputes_metrics_from_records():
    row = summary_row(_report("a", [1, 2, 5, None], avg_chars=200), ks=(1, 3))
    assert row["Hit@1"] == pytest.approx(0.25)
    assert row["Hit@3"] == pytest.approx(0.5)
    assert row["MRR"] == pytest.approx(0.425)
    assert row["chars_top3"] == pytest.approx(600)
    assert row["hit3_per_1000_chars"] == pytest.approx(0.5 / 0.6)


def test_paired_hits_counts_only_one_side():
    a = _report("a", [1, 1, 5, None])
    b = _report("b", [1, 4, 2, None])
    p = paired_hits(a, b, 3)          # k=3
    # سؤال ۱: فقط a (1 در برابر 4)؛ سؤال ۲: فقط b (5 در برابر 2)
    assert p == {"n": 4, "only_a": 1, "only_b": 1}


def test_to_markdown_has_row_per_report():
    rows = [summary_row(_report("x", [1, 1])), summary_row(_report("y", [2, None]))]
    md = to_markdown(rows)
    assert md.count("\n") == 3                    # سرستون + جداکننده + دو ردیف
    assert md.splitlines()[2].startswith("| x |")