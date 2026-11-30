import json
import time

import numpy as np

from dana.chunking import split_sentences
from dana.embed import embed_query

#ایندکس (مجموعه) = ماتریس + لیست تکه‌ها
def load_index(chunks_path, emb_path):
    with open(chunks_path, encoding="utf-8") as f:
        chunks = json.load(f)
    matrix = np.load(emb_path)
    assert len(chunks) == matrix.shape[0], "تعداد تکه‌ها با ردیف‌های ماتریس برابر نیست"
    assert all(c["id"] == i for i, c in enumerate(chunks)), "ترتیب id ها به هم خورده"
    return chunks, matrix


def search(model, query: str, chunks: list[dict], matrix, k: int = 5) -> list[dict]:
    q = embed_query(model, query)
    scores = matrix @ q
    top = np.argsort(-scores)[:k]
    return [{"score": float(scores[i]), **chunks[i]} for i in top]


def best_sentence(model, q_vec, text: str) -> dict:
    """مرتبط‌ترین جمله‌ی داخل یک تکه نسبت به سؤال (همان «پاسخ» قابل نمایش)."""
    sents = split_sentences(text)
    if len(sents) <= 1:
        return {"sentence": text, "score": None}
    vecs = model.encode(["passage: " + s for s in sents], normalize_embeddings=True)
    scores = vecs @ q_vec
    j = int(np.argmax(scores))
    return {"sentence": sents[j], "score": float(scores[j])}


def search_timed(model, query: str, chunks: list[dict], matrix, k: int = 5,
                 with_answer: bool = True):
    """مثل search، ولی زمان هر مرحله را هم برمی‌گرداند.

    مراحل زمان‌سنجی:
      embed_ms  : تبدیل سؤال به بردار
      scan_ms   : ضرب ماتریسی brute-force روی همه‌ی تکه‌ها + انتخاب k نتیجه‌ی برتر
      answer_ms : پیدا کردن بهترین جمله داخل k تکه‌ی برتر (اختیاری)
    """
    t0 = time.perf_counter()
    q = embed_query(model, query)
    t1 = time.perf_counter()
    scores = matrix @ q
    top = np.argsort(-scores)[:k]
    results = [{"score": float(scores[i]), **chunks[i]} for i in top]
    t2 = time.perf_counter()

    if with_answer:
        for r in results:
            r["answer"] = best_sentence(model, q, r["text"])
    t3 = time.perf_counter()

    timings = {
        "embed_ms": (t1 - t0) * 1000,
        "scan_ms": (t2 - t1) * 1000,
        "answer_ms": (t3 - t2) * 1000,
        "total_ms": (t3 - t0) * 1000,
        "n_chunks": len(chunks),
    }
    return results, timings
