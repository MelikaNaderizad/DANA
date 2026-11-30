import pytest

from dana.chunking import chunk_text, split_sentences, chunk_sentences, chunk_article


# ---------- chunk_text (کاراکتری) ----------

def test_chunk_text_numeric_example():
    text = "0123456789abcdefghijklmno"  # 25 کاراکتر
    assert chunk_text(text, size=10, overlap=3) == [
        "0123456789", "789abcdefg", "efghijklmn", "lmno",
    ]


def test_chunk_text_no_redundant_tail():
    text = "0123456789abcdefghijklmn"  # 24 کاراکتر: تکهٔ سوم به انتها می‌رسد
    chunks = chunk_text(text, size=10, overlap=3)
    assert len(chunks) == 3
    assert chunks[-1] == "efghijklmn"


def test_chunk_text_rejects_bad_overlap():
    with pytest.raises(ValueError):
        chunk_text("abc", size=10, overlap=10)


# ---------- chunk_sentences (جمله‌ای) ----------

def test_chunk_sentences_with_overlap():
    a, b, c, d, e = "a" * 30, "b" * 40, "c" * 25, "d" * 50, "e" * 20
    chunks = chunk_sentences([a, b, c, d, e], size=100, overlap_sents=1)
    assert chunks == [
        f"{a} {b} {c}",
        f"{c} {d} {e}",
    ]


def test_overlap_dropped_when_sentences_too_long():
    a, b, c = "a" * 320, "b" * 210, "c" * 100
    chunks = chunk_sentences([a, b, c], size=500, overlap_sents=1)
    assert chunks == [a, f"{b} {c}"]


def test_single_long_sentence_stays_one_chunk():
    long_sentence = "x" * 600
    assert chunk_sentences([long_sentence], size=500) == [long_sentence]


# ---------- split_sentences و chunk_article ----------

def test_split_sentences_respects_paragraphs():
    text = "جمله اول است.\n\nجمله دوم است."
    assert split_sentences(text) == ["جمله اول است.", "جمله دوم است."]


def test_chunk_article_metadata():
    article = {"title": "تئاتر", "text": "جمله اول است. جمله دوم است."}
    chunks = chunk_article(7, article, size=500)
    assert len(chunks) == 1
    assert chunks[0] == {
        "article_id": 7,
        "title": "تئاتر",
        "chunk_id": 0,
        "text": "جمله اول است. جمله دوم است.",
    }