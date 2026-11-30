import numpy as np
import pytest

from dana.embed import (
    embed_chunks,
    embed_query,
    load_model,
    model_dim,
    passage_text,
    prefixes,
)

@pytest.fixture(scope="module")
def model():
    return load_model()


def test_passage_text_format():
    chunk = {"title": "تئاتر", "text": "جمله اول است."}
    assert passage_text(chunk) == "passage: تئاتر. جمله اول است."


def test_embed_chunks_shape_and_norm(model):
    chunks = [
        {"title": "الف", "text": "جمله اول است."},
        {"title": "ب", "text": "جمله دوم است."},
    ]
    vecs = embed_chunks(model, chunks)
    assert vecs.shape == (2, 384)
    assert np.allclose(np.linalg.norm(vecs, axis=1), 1.0, atol=1e-4)


def test_embed_query_shape_and_norm(model):
    q = embed_query(model, "نخستین سالن نمایش ایران کجا بود؟")
    assert q.shape == (384,)
    assert np.isclose(np.linalg.norm(q), 1.0, atol=1e-4)


def test_relevant_chunk_scores_higher(model):
    chunks = [
        {"title": "تئاتر", "text": "تئاتر ملی در سال ۱۳۲۹ قمری نخستین مکان مستقل نمایش در ایران بود."},
        {"title": "ناپلئون", "text": "ناپلئون در نبرد واترلو شکست خورد."},
    ]
    vecs = embed_chunks(model, chunks)
    q = embed_query(model, "نخستین سالن نمایش مستقل در ایران کجا بود؟")
    scores = vecs @ q
    assert scores[0] > scores[1]

def test_prefixes_e5():
    assert prefixes("intfloat/multilingual-e5-base") == ("query: ", "passage: ")


def test_prefixes_bge_m3_empty():
    assert prefixes("BAAI/bge-m3") == ("", "")


def test_model_dim_matches_output(model):
    vecs = embed_chunks(model, [{"title": "الف", "text": "جمله اول است."}])
    assert vecs.shape[1] == model_dim(model)