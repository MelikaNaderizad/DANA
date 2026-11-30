import pytest

from dana.metrics import reciprocal_rank, hit_at_k, mrr, compute_metrics


def test_reciprocal_rank_values():
    assert reciprocal_rank(1) == 1.0
    assert reciprocal_rank(2) == pytest.approx(0.5)
    assert reciprocal_rank(4) == pytest.approx(0.25)


def test_reciprocal_rank_not_found_is_zero():
    assert reciprocal_rank(None) == 0.0


def test_reciprocal_rank_rejects_zero():
    with pytest.raises(ValueError):
        reciprocal_rank(0)


# مثال دستی از توضیح: رتبه‌ها ۱، ۲، ۵، پیدا نشد
RANKS = [1, 2, 5, None]


def test_hit_at_k_grows_with_k():
    assert hit_at_k(RANKS, 1) == pytest.approx(0.25)
    assert hit_at_k(RANKS, 3) == pytest.approx(0.5)
    assert hit_at_k(RANKS, 5) == pytest.approx(0.75)


def test_mrr_hand_example():
    # (1 + 0.5 + 0.2 + 0) / 4
    assert mrr(RANKS) == pytest.approx(0.425)


def test_mixed_ranks_hit_and_mrr():
    ranks = [2, 1, None, 4]
    assert hit_at_k(ranks, 3) == pytest.approx(0.5)
    assert mrr(ranks) == pytest.approx(0.4375)


def test_same_hit_different_mrr():
    # هر دو Hit@3 = 1 دارند ولی MRR فرق می‌کند
    a, b = [1, 1, 1], [3, 3, 3]
    assert hit_at_k(a, 3) == hit_at_k(b, 3) == 1.0
    assert mrr(a) == pytest.approx(1.0)
    assert mrr(b) == pytest.approx(1 / 3)


def test_all_not_found():
    assert hit_at_k([None, None], 5) == 0.0
    assert mrr([None, None]) == 0.0


def test_empty_list_rejected():
    with pytest.raises(ValueError):
        hit_at_k([], 3)
    with pytest.raises(ValueError):
        mrr([])


def test_compute_metrics_keys():
    s = compute_metrics(RANKS, ks=(1, 3))
    assert set(s) == {"Hit@1", "Hit@3", "MRR"}
    assert s["Hit@3"] == pytest.approx(0.5)