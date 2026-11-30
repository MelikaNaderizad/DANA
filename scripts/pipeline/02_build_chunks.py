"""train + test articles -> chunks.json (parent ها) + meta.json
اجرا:  python scripts/pipeline/02_build_chunks.py

نکته: اول train بعد test به هم چسبانده می‌شوند، تا article_id ها تکراری نشوند.
مقاله‌های با article_id >= n_train مال test هستند (در meta.json ذخیره می‌شود).
"""
import argparse
import json

from dana.chunking import chunk_corpus
from dana.config import DATA_PROCESSED

SIZE = 800
OVERLAP_SENTS = 1


def load_articles(split: str) -> list[dict]:
    path = DATA_PROCESSED / f"{split}_articles.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=SIZE,
                    help=f"حداکثر طول هر parent به کاراکتر (پیش‌فرض {SIZE})")
    a = ap.parse_args()

    train = load_articles("train")
    test = load_articles("test")
    articles = train + test          # ترتیب مهم است: اول train

    chunks = chunk_corpus(articles, size=a.size, overlap_sents=OVERLAP_SENTS)
    assert all(c["id"] == i for i, c in enumerate(chunks)), "ترتیب id ها به هم خورده"

    out = DATA_PROCESSED / "chunks.json"
    # نسخه‌ی قبلی را یک بار پشتیبان بگیر
    backup = DATA_PROCESSED / "chunks_old.json"
    if out.exists() and not backup.exists():
        out.replace(backup)
        print("نسخه‌ی قبلی ذخیره شد:", backup.name)

    with open(out, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    meta = {
        "n_train": len(train),
        "n_test": len(test),
        "n_chunks": len(chunks),
        "n_chunks_train": sum(1 for c in chunks if c["article_id"] < len(train)),
    }
    with open(DATA_PROCESSED / "meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"اندازه‌ی parent: {a.size} | پوشه: {DATA_PROCESSED}")
    print(f"مقاله: {len(train)} train + {len(test)} test = {len(articles)}")
    print(f"parent: {len(chunks)} (train: {meta['n_chunks_train']}, "
          f"test: {len(chunks) - meta['n_chunks_train']})")


if __name__ == "__main__":
    main()