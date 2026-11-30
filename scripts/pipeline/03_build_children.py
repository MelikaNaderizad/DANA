"""chunks.json -> children.json + children_embeddings.npy
هر جمله‌ی داخل هر parent یک child می‌شود (بدون اورلپ در سطح child).
اجرا:  python scripts/pipeline/03_build_children.py
"""
import json

import numpy as np

from dana.chunking import split_sentences
from dana.config import DATA_PROCESSED
from dana.embed import embed_chunks, load_model, model_dim

MIN_CHARS = 20  # جمله‌های خیلی کوتاه با جمله‌ی قبلی ادغام می‌شوند


def merge_short(sentences: list[str], min_chars: int = MIN_CHARS) -> list[str]:
    out: list[str] = []
    for s in sentences:
        if out and len(out[-1]) < min_chars:
            out[-1] = out[-1] + " " + s
        else:
            out.append(s)
    if len(out) > 1 and len(out[-1]) < min_chars:   # جمله‌ی کوتاه آخر
        last = out.pop()                 # اول بردار، بعد به جمله‌ی قبلی بچسبان
        out[-1] = out[-1] + " " + last
    return out


def build_children(parents: list[dict]) -> tuple[list[dict], int]:
    """از parent ها child می‌سازد. برمی‌گرداند: (children, تعداد جمله‌ی تکراری حذف‌شده)."""
    children: list[dict] = []
    dropped = 0
    prev_article = None
    prev_last = None   # آخرین جمله‌ی parent قبلی (قبل از هر حذفی)

    for p in parents:
        sents = split_sentences(p["text"])
        if not sents:
            continue

        last = sents[-1]
        # اورلپ parent: اولین جمله = آخرین جمله‌ی parent قبلی همان مقاله -> تکراری است
        if p["article_id"] == prev_article and sents[0] == prev_last:
            sents = sents[1:]
            dropped += 1
        prev_article, prev_last = p["article_id"], last

        for j, s in enumerate(merge_short(sents)):
            children.append({
                "parent_id": p["id"],
                "article_id": p["article_id"],
                "title": p["title"],
                "sent_index": j,
                "text": s,
            })

    for i, c in enumerate(children):
        c["id"] = i
    return children, dropped


def main():
    with open(DATA_PROCESSED / "chunks.json", encoding="utf-8") as f:
        parents = json.load(f)

    children, dropped = build_children(parents)

    n_articles = len({p["article_id"] for p in parents})
    lens = [len(c["text"]) for c in children]
    print(f"{len(parents)} parent -> {len(children)} child "
          f"(میانگین {len(children)/len(parents):.1f} در هر parent)")
    print(f"جمله‌ی تکراری حذف‌شده: {dropped} "
          f"(حداکثر انتظار: {len(parents) - n_articles})")
    print(f"طول child — میانگین: {sum(lens)//len(lens)} | "
          f"کمترین: {min(lens)} | بیشترین: {max(lens)} | "
          f"بالای ۸۰۰ کاراکتر: {sum(1 for n in lens if n > 800)}")

    model = load_model()
    # embed_chunks از passage_text استفاده می‌کند: "passage: عنوان. متن"
    vecs = embed_chunks(model, children, batch_size=64)
    assert vecs.shape == (len(children), model_dim(model))
    with open(DATA_PROCESSED / "children.json", "w", encoding="utf-8") as f:
        json.dump(children, f, ensure_ascii=False, indent=2)
    np.save(DATA_PROCESSED / "children_embeddings.npy", vecs)
    print("ذخیره شد: children.json + children_embeddings.npy")


if __name__ == "__main__":
    main()