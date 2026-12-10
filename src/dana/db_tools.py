"""ابزارهای دانشی agent: جست‌وجو و گرفتن مقاله‌ی کامل.

search_fn و article_fn از بیرون می‌آیند (مثل rag.py) تا بدون دیتابیس تست‌پذیر باشد.
sources لیستی است که هر متنی که به مدل داده می‌شود با شماره‌اش در آن ثبت می‌شود.
"""

MAX_K = 5

# p0 همان parent داده‌شده است؛ p همه‌ی parent های هم‌مقاله‌ی آن؛ child ها به ترتیب متن
ARTICLE_SQL = """
SELECT p.title, c.text
FROM parents p0
JOIN parents p ON p.article_id = p0.article_id
JOIN children c ON c.parent_id = p.id
WHERE p0.id = %(pid)s
ORDER BY p.chunk_id, c.sent_index
"""


def fetch_article(conn, parent_id: int) -> tuple[str, str] | None:
    """(عنوان, متن کامل) مقاله‌ی این parent را برمی‌گرداند؛ اگر parent نبود None."""
    rows = conn.execute(ARTICLE_SQL, {"pid": parent_id}).fetchall()
    if not rows:
        return None
    return rows[0][0], " ".join(row[1] for row in rows)


def make_knowledge_handlers(search_fn, article_fn, sources: list) -> dict:
    """handler های search و article_get را می‌سازد.

    search_fn(query, k) ← ردیف‌های (id, title, text, ...)؛ article_fn(parent_id) ← (title, text) یا None.
    """

    def search(query: str, k: int = 3) -> str:
        k = int(k)
        if not 1 <= k <= MAX_K:
            raise ValueError(f"k باید بین ۱ و {MAX_K} باشد")
        lines = []
        for row in search_fn(query, k):
            parent_id, title, text = row[0], row[1], row[2]
            number = len(sources) + 1  # شماره‌گذاری بین چند تماس ادامه پیدا می‌کند
            sources.append({"n": number, "parent_id": parent_id, "title": title, "text": text})
            lines.append(f"[{number}] {title} (parent_id={parent_id}): {text}")
        return "\n\n".join(lines) if lines else "نتیجه‌ای پیدا نشد."

    def article_get(parent_id: int) -> str:
        parent_id = int(parent_id)
        article = article_fn(parent_id)
        if article is None:
            raise ValueError(f"parent_id={parent_id} وجود ندارد")
        title, text = article
        for source in sources:  # چند parent ممکن است مال یک مقاله باشند
            if source["text"] == text:
                return f"این مقاله قبلاً آمده است: منبع [{source['n']}]."
        number = len(sources) + 1
        number = len(sources) + 1
        sources.append({"n": number, "parent_id": parent_id, "title": title, "text": text})
        return f"[{number}] {title} (مقاله‌ی کامل): {text}"

    return {"search": search, "article_get": article_get}