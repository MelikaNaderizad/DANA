"""embeddings.npy را فقط یک بار از روی chunks.json می‌سازد (برای جستجوی brute-force).
اگر فایل سالم و هم‌اندازه با چانک‌ها باشد، چیزی دوباره ساخته نمی‌شود.
اجرا:  python scripts/build_embeddings.py
"""
import json
import time
from pathlib import Path

import numpy as np

from dana.config import DATA_PROCESSED
from dana.embed import embed_chunks, load_model


def main():
    chunks_path = DATA_PROCESSED / "chunks.json"
    emb_path = DATA_PROCESSED / "embeddings.npy"

    with open(chunks_path, encoding="utf-8") as f:
        chunks = json.load(f)
    assert all(c["id"] == i for i, c in enumerate(chunks)), "ترتیب id ها به هم خورده"

    # اگر فایل از قبل سالم است، دوباره نساز (جلوگیری از ۱۱ دقیقه کار اضافه)
    if emb_path.exists() and np.load(emb_path).shape[0] == len(chunks):
        print("embeddings.npy سالم و به‌روز است؛ چیزی ساخته نشد.")
        return

    model = load_model()
    t0 = time.perf_counter()
    vecs = embed_chunks(model, chunks, batch_size=64)
    dt = time.perf_counter() - t0
    assert vecs.shape[0] == len(chunks)

    # اول در فایل موقت بنویس تا اگر خطا شد، بردارها گم نشوند
    tmp_path = DATA_PROCESSED / "embeddings_new.npy"
    try:
        np.save(tmp_path, vecs)
        tmp_path.replace(emb_path)
    except OSError as e:
        fallback = Path.home() / "embeddings_backup.npy"
        np.save(fallback, vecs)
        print("ذخیره شکست خورد:", repr(str(emb_path)), e)
        print("بردارها اینجا ذخیره شد:", fallback)
        raise

    print(f"ذخیره شد: {emb_path.name} | شکل {vecs.shape} | {vecs.dtype} | {dt:.0f} ثانیه")
    print("طول بردارها (باید ~1 باشد):", np.linalg.norm(vecs, axis=1)[:3])


if __name__ == "__main__":
    main()