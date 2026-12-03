import psycopg
from pgvector.psycopg import register_vector

from dana.embed import load_model
from dana.search_pg import DSN, search

QUESTIONS = [
    "سلام",
    "حالت چطوره",
    "سلامتی شما چطور است",
    "تولد حافظ کی بود",
    "پایتخت ژاپن کجاست",
    "دوره ادو چه زمانی بود",
]

model = load_model()
with psycopg.connect(DSN) as conn:
    register_vector(conn)
    for q in QUESTIONS:
        rows = search(model, conn, q, k=3)
        scores = [round(float(r[3]), 3) for r in rows]
        print(q, "->", scores)