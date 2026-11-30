import json

import numpy as np
import pytest

from dana.embed import load_model, embed_chunks
from dana.search import load_index, search


@pytest.fixture(scope="module")
def model():
    return load_model()


def _write_index(tmp_path, chunks, matrix):
    chunks_path = tmp_path / "chunks.json"
    emb_path = tmp_path / "emb.npy"
    chunks_path.write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    np.save(emb_path, matrix)
    return chunks_path, emb_path


def test_load_index_ok(tmp_path):
    chunks = [{"id": 0, "title": "الف", "text": "ا"}, {"id": 1, "title": "ب", "text": "ب"}]
    matrix = np.zeros((2, 4), dtype=np.float32)
    c_path, e_path = _write_index(tmp_path, chunks, matrix)
    loaded_chunks, loaded_matrix = load_index(c_path, e_path)
    assert loaded_chunks == chunks
    assert loaded_matrix.shape == (2, 4)


def test_load_index_rejects_count_mismatch(tmp_path):
    chunks = [{"id": 0, "title": "الف", "text": "ا"}, {"id": 1, "title": "ب", "text": "ب"}]
    matrix = np.zeros((3, 4), dtype=np.float32)
    c_path, e_path = _write_index(tmp_path, chunks, matrix)
    with pytest.raises(AssertionError):
        load_index(c_path, e_path)


def test_load_index_rejects_bad_ids(tmp_path):
    chunks = [{"id": 1, "title": "الف", "text": "ا"}, {"id": 0, "title": "ب", "text": "ب"}]
    matrix = np.zeros((2, 4), dtype=np.float32)
    c_path, e_path = _write_index(tmp_path, chunks, matrix)
    with pytest.raises(AssertionError):
        load_index(c_path, e_path)


def test_search_returns_best_first(model):
    chunks = [
        {"id": 0, "title": "تئاتر", "text": "تئاتر ملی در سال ۱۳۲۹ قمری نخستین مکان مستقل نمایش در ایران بود."},
        {"id": 1, "title": "ناپلئون", "text": "ناپلئون در نبرد واترلو شکست خورد."},
        {"id": 2, "title": "سوخت فسیلی", "text": "نفت و گاز مهم‌ترین سوخت‌های فسیلی جهان هستند."},
    ]
    matrix = embed_chunks(model, chunks)
    results = search(model, "نخستین سالن نمایش مستقل در ایران کجا بود؟", chunks, matrix, k=2)
    assert len(results) == 2
    assert results[0]["id"] == 0
    assert results[0]["score"] >= results[1]["score"]