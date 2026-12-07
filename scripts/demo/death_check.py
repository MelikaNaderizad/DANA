import psycopg
from pgvector.psycopg import register_vector

from dana.embed import load_model
from dana.search_pg import DSN, search

QUERIES = ["وفات حافظ", "حافظ در چه سالی درگذشت", "مرگ حافظ شیرازی"]

model = load_model()
with psycopg.connect(DSN) as conn:
    register_vector(conn)
    for q in QUERIES:
        print("\n==", q)
        for r in search(model, conn, q, k=10):
            has = any(w in r[2] for w in ("درگذشت", "وفات", "۷۹۲", "مرگ"))
            print(f"  parent={r[0]}  score={float(r[3]):.3f}  {'✓' if has else '-'}  {r[2][:70]}")