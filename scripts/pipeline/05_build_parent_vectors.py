"""parent_vector و parent_edges را در Postgres بساز.

parent_vector : بردار هر parent = میانگین (نرمال‌شده‌ی) بردار child هایش
parent_edges  : برای هر parent، k تا parent شبیه‌تر؛ w = شباهت کسینوسی

نیازمندی: قبلاً python scripts/load_pg.py اجرا شده باشد.
اجرا:      python scripts/build_parent_vectors.py -k 10
"""
import argparse
import json
import os

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

from dana.config import DATA_PROCESSED
from dana.schema import load_schema

DSN = os.getenv("DATABASE_URL", "postgresql://dana:dana@localhost:5432/dana")


def build_vectors(children, child_vecs, n_parents):
    """میانگین بردار child ها برای هر parent، بعد نرمال‌سازی."""
    parent_ids = np.array([c["parent_id"] for c in children])
    sums = np.zeros((n_parents, child_vecs.shape[1]), dtype=np.float32)
    np.add.at(sums, parent_ids, child_vecs)           # جمع بردارها به تفکیک parent
    counts = np.bincount(parent_ids, minlength=n_parents)
    assert (counts > 0).all(), "parent ای بدون child پیدا شد"
    means = sums / counts[:, None]                    # میانگین
    means /= np.linalg.norm(means, axis=1, keepdims=True)         # طول = ۱
    return means.astype(np.float32)


def build_edges(V, k):
    """برای هر parent، k همسایه‌ی نزدیک. هر جفت فقط یک بار (p1 < p2)."""
    sim = V @ V.T                                     # ماتریس n×n شباهت کسینوسی
    np.fill_diagonal(sim, -np.inf)                    # parent با خودش جفت نشود
    top = np.argpartition(-sim, k, axis=1)[:, :k]     # اندیس k بزرگ‌ترین در هر سطر
    edges = {}
    for i in range(len(V)):
        for j in top[i]:
            p1, p2 = (i, int(j)) if i < j else (int(j), i)
            edges[(p1, p2)] = float(sim[i, j])        # کسینوس متقارن است؛ تکرار بی‌ضرر
    return [(p1, p2, w) for (p1, p2), w in edges.items()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", type=int, default=10, help="هر parent به چند همسایه وصل شود")
    a = ap.parse_args()

    parents = json.load(open(DATA_PROCESSED / "chunks.json", encoding="utf-8"))
    children = json.load(open(DATA_PROCESSED / "children.json", encoding="utf-8"))
    child_vecs = np.load(DATA_PROCESSED / "children_embeddings.npy")
    assert len(children) == len(child_vecs), "children و embedding هم‌اندازه نیستند"
    dim = child_vecs.shape[1]
    assert all(p["id"] == i for i, p in enumerate(parents)), "id های parent پشت‌سرهم نیستند"

    V = build_vectors(children, child_vecs, len(parents))
    edges = build_edges(V, a.k)

    with psycopg.connect(DSN) as conn:
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute(load_schema(dim))
            cur.execute("TRUNCATE parent_vector, parent_edges")
            cur.executemany(
                "INSERT INTO parent_vector (parent_id, embedding) VALUES (%s, %s)",
                [(i, V[i]) for i in range(len(V))],
            )
            cur.executemany(
                "INSERT INTO parent_edges (p1, p2, w) VALUES (%s, %s, %s)", edges
            )
        conn.commit()
    print(f"{len(V)} بردار parent و {len(edges)} یال (k={a.k}) ذخیره شد.")


if __name__ == "__main__":
    main()