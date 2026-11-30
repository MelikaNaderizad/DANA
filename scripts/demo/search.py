"""جستجو: جمله‌ها را پیدا کن، چانک کامل را برگردان.
اجرا: python scripts/search_pg.py "سؤال من" -k 3
"""
import argparse

import psycopg
from pgvector.psycopg import register_vector

from dana.embed import load_model
from dana.search_pg import DSN, search

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("-k", type=int, default=3)
    a = ap.parse_args()
    model = load_model()
    with psycopg.connect(DSN) as conn:
        register_vector(conn)
        for pid, title, text, best, n, sent in search(model, conn, a.query, a.k):
            print(f"\n[{best:.3f}] parent={pid} | {title} | {n} جمله‌ی مرتبط")
            print("جمله‌ی برنده:", sent)
            print("چانک:", text[:300])