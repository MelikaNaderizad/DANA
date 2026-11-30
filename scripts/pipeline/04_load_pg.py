"""parents + children را در Postgres/pgvector بریز.
نیازمندی:  pip install "psycopg[binary]" pgvector
اجرا:      python scripts/pipeline/04_load_pg.py
"""
import json
import os

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

from dana.config import DATA_PROCESSED
from dana.schema import load_schema

DSN = os.getenv("DATABASE_URL", "postgresql://dana:dana@localhost:5432/dana")


def main():
    parents = json.load(open(DATA_PROCESSED / "chunks.json", encoding="utf-8"))
    children = json.load(open(DATA_PROCESSED / "children.json", encoding="utf-8"))
    vecs = np.load(DATA_PROCESSED / "children_embeddings.npy")
    assert len(children) == len(vecs), "children و embedding هم‌اندازه نیستند"
    dim = vecs.shape[1]

    with psycopg.connect(DSN, autocommit=True) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    with psycopg.connect(DSN) as conn:
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute(load_schema(dim))
            cur.execute("TRUNCATE children, parents RESTART IDENTITY CASCADE")

            cur.executemany(
                "INSERT INTO parents (id, article_id, title, chunk_id, text) "
                "VALUES (%s,%s,%s,%s,%s)",
                [(p["id"], p["article_id"], p["title"], p["chunk_id"], p["text"])
                 for p in parents],
            )
            # ایندکس HNSW را بعد از درج بساز تا لود سریع‌تر باشد
            cur.execute("DROP INDEX IF EXISTS children_hnsw_idx")
            cur.executemany(
                "INSERT INTO children (parent_id, sent_index, text, embedding) "
                "VALUES (%s,%s,%s,%s)",
                [(c["parent_id"], c["sent_index"], c["text"], v)
                 for c, v in zip(children, vecs)],
            )
            cur.execute("CREATE INDEX children_hnsw_idx ON children "
                        "USING hnsw (embedding vector_cosine_ops)")
        conn.commit()
    print(f"{len(parents)} parent و {len(children)} child وارد شد.")


if __name__ == "__main__":
    main()
