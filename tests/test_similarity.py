import pytest
from dana.similarity import cosine


def test_same_direction():
    assert cosine([1, 2, 3], [2, 4, 6]) == pytest.approx(1.0)


def test_opposite_direction():
    assert cosine([1, 2, 3], [-1, -2, -3]) == pytest.approx(-1.0)


def test_orthogonal():
    assert cosine([1, 0], [0, 1]) == pytest.approx(0.0)


def test_known_value():
    # dot = 1×2 + 2×1 = 4،  طول‌ها √5 و √5 ← 4/5
    assert cosine([1, 2], [2, 1]) == pytest.approx(0.8)


def test_scale_does_not_matter():
    assert cosine([1, 2, 3], [10, 20, 30]) == pytest.approx(cosine([1, 2, 3], [1, 2, 3]))


def test_zero_vector_raises():
    with pytest.raises(ValueError):
        cosine([0, 0, 0], [1, 2, 3])