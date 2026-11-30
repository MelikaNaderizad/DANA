"""منطق جست‌وجوی جمله‌محور روی Postgres: جمله‌ها را پیدا کن، parent کامل را برگردان."""
import os

from dana.embed import embed_query
from dana.preprocess import normalize_text

DSN = os.getenv("DATABASE_URL", "postgresql://dana:dana@localhost:5432/dana")

SQL = """
WITH hits AS (
    SELECT parent_id, text, 1 - (embedding <=> %(q)s) AS score
    FROM children
    ORDER BY embedding <=> %(q)s
    LIMIT %(n)s
), ranked AS (
    SELECT parent_id, MAX(score) AS best, COUNT(*) AS n_hits,
           (ARRAY_AGG(text ORDER BY score DESC))[1] AS best_sentence
    FROM hits GROUP BY parent_id
    ORDER BY best DESC LIMIT %(k)s
)
SELECT p.id, p.title, p.text, r.best, r.n_hits, r.best_sentence
FROM ranked r JOIN parents p ON p.id = r.parent_id
ORDER BY r.best DESC
"""


def search(model, conn, query: str, k: int = 3, n_sentences: int = 30):
    q = embed_query(model, normalize_text(query))
    return conn.execute(SQL, {"q": q, "n": n_sentences, "k": k}).fetchall()