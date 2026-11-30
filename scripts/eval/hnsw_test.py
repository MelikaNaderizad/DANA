"""آزمایش HNSW روی دیتابیس خودت: جستجوی دقیق در برابر جستجوی HNSW.

اجرا:
  python scripts/hnsw_test.py "ناپلئون در چه نبردی شکست خورد؟"     # یک سؤال
  python scripts/hnsw_test.py                                       # حالت تعاملی
  python scripts/hnsw_test.py --file questions.json                 # چند سؤال

questions.json می‌تواند این شکل باشد:
  [{"id": 1, "question": "..."}, ...]    یا    ["سؤال اول", "سؤال دوم"]

چه می‌کند؟
  ۱) «دقیق»: ایندکس را کنار می‌گذارد و فاصله‌ی سؤال را با همه‌ی child ها حساب می‌کند.
  ۲) «HNSW»: با ایندکس جستجو می‌کند، با چند مقدار ef_search.
  ۳) recall = چند درصد از نتیجه‌های دقیق را HNSW هم پیدا کرد.
"""
import argparse
import json
import os
import statistics
import time

import psycopg
from pgvector.psycopg import register_vector

from dana.embed import embed_query, load_model
from dana.preprocess import normalize_text

DSN = os.getenv("DATABASE_URL", "postgresql://dana:dana@localhost:5432/dana")

SQL = """
SELECT c.id, c.parent_id, c.text, p.title, 1 - (c.embedding <=> %(q)s) AS score
FROM children c JOIN parents p ON p.id = c.parent_id
ORDER BY c.embedding <=> %(q)s
LIMIT %(n)s
"""
# برای مقایسه‌ی سرعت، join را کنار می‌گذاریم: فقط خود جستجوی برداری
SQL_FAST = """
SELECT id, parent_id, text, 1 - (embedding <=> %(q)s) AS score
FROM children
ORDER BY embedding <=> %(q)s
LIMIT %(n)s
"""


def setup(conn, mode: str, ef: int | None):
    """تنظیمات فقط برای همین تراکنش (set_config با true = LOCAL)."""
    if mode == "exact":
        # ایندکس را کنار بگذار -> پایگاه داده همه‌ی ردیف‌ها را می‌خواند -> جواب دقیق
        conn.execute("SELECT set_config('enable_indexscan', 'off', true)")
    else:
        # مطمئن شو ایندکس استفاده می‌شود (روی جدول کوچک، planner گاهی سراغ ایندکس نمی‌رود)
        conn.execute("SELECT set_config('enable_seqscan', 'off', true)")
        conn.execute("SELECT set_config('hnsw.ef_search', %s, true)", (str(ef),))


def run(conn, qvec, n: int, mode: str, ef: int | None = None):
    """یک بار جستجو. برمی‌گرداند: (ردیف‌ها, میلی‌ثانیه)."""
    with conn.transaction():
        setup(conn, mode, ef)
        t0 = time.perf_counter()
        rows = conn.execute(SQL_FAST, {"q": qvec, "n": n}).fetchall()
        ms = (time.perf_counter() - t0) * 1000
    return rows, ms


def timed(conn, qvec, n, mode, ef=None, reps=5):
    """یک بار گرم‌کردن، بعد میانه‌ی چند اجرا (اولین اجرا همیشه کندتر است)."""
    rows, _ = run(conn, qvec, n, mode, ef)
    times = [run(conn, qvec, n, mode, ef)[1] for _ in range(reps)]
    return rows, statistics.median(times)


def uses_hnsw_index(conn, qvec, n, mode, ef=None) -> bool:
    """با EXPLAIN نگاه می‌کند آیا برنامه‌ی اجرا از ایندکس HNSW استفاده کرد."""
    with conn.transaction():
        setup(conn, mode, ef)
        plan = conn.execute("EXPLAIN " + SQL_FAST, {"q": qvec, "n": n}).fetchall()
    return any("children_hnsw_idx" in r[0] for r in plan)


def recall(exact_rows, rows) -> float:
    exact_ids = {r[0] for r in exact_rows}
    return len(exact_ids & {r[0] for r in rows}) / max(len(exact_ids), 1)


def show_top(conn, qvec, n, show):
    """نتیجه‌ی دقیق را با عنوان مقاله نشان می‌دهد (برای قضاوت درباره‌ی مرتبط بودن)."""
    with conn.transaction():
        setup(conn, "exact", None)
        rows = conn.execute(SQL, {"q": qvec, "n": n}).fetchall()
    print(f"\n── {show} نتیجه‌ی اول (جستجوی دقیق) ──")
    for rank, (cid, pid, text, title, score) in enumerate(rows[:show], 1):
        print(f"{rank}. [{score:.3f}] «{title}» (parent={pid})")
        print("   ", text[:160].replace("\n", " "))


def compare_one(conn, qvec, n, efs, reps):
    exact_rows, exact_ms = timed(conn, qvec, n, "exact", reps=reps)
    result = [("دقیق (بدون ایندکس)", None, exact_ms, len(exact_rows), 1.0)]
    for ef in efs:
        rows, ms = timed(conn, qvec, n, "hnsw", ef, reps=reps)
        result.append((f"HNSW ef_search={ef}", ef, ms, len(rows), recall(exact_rows, rows)))
    return result


def print_table(result, n):
    print(f"\n── دقیق در برابر HNSW (n={n}) ──")
    print(f"{'حالت':<24}{'زمان ms':>9}{'برگشتی':>9}{'recall':>9}")
    for name, ef, ms, cnt, rec in result:
        rec_txt = "—" if ef is None else f"{rec:.0%}"
        print(f"{name:<24}{ms:>9.2f}{cnt:>9}{rec_txt:>9}")


def embed(model, text):
    return embed_query(model, normalize_text(text))


def load_questions(path):
    data = json.load(open(path, encoding="utf-8"))
    return [d if isinstance(d, str) else d["question"] for d in data]


def main():
    ap = argparse.ArgumentParser(description="HNSW در برابر جستجوی دقیق")
    ap.add_argument("question", nargs="?", help="یک سؤال؛ اگر ندهی حالت تعاملی")
    ap.add_argument("--file", help="فایل JSON سؤال‌ها")
    ap.add_argument("-n", type=int, default=10, help="چند نتیجه (پیش‌فرض ۱۰)")
    ap.add_argument("--ef", default="5,10,40,100,200", help="مقادیر ef_search، با ویرگول")
    ap.add_argument("--show", type=int, default=5, help="چند نتیجه‌ی اول چاپ شود")
    a = ap.parse_args()
    efs = [int(x) for x in a.ef.split(",")]

    model = load_model()
    with psycopg.connect(DSN, autocommit=True) as conn:
        register_vector(conn)
        total = conn.execute("SELECT count(*) FROM children").fetchone()[0]
        print(f"تعداد child در دیتابیس: {total}")

        # ── حالت فایل: خلاصه برای چند سؤال ──
        if a.file:
            questions = load_questions(a.file)
            sums = {ef: [] for ef in efs}
            times = {ef: [] for ef in efs}
            exact_times = []
            for i, text in enumerate(questions, 1):
                qvec = embed(model, text)
                res = compare_one(conn, qvec, a.n, efs, reps=3)
                exact_times.append(res[0][2])
                for name, ef, ms, cnt, rec in res[1:]:
                    sums[ef].append(rec)
                    times[ef].append(ms)
                line = " ".join(f"ef{ef}:{r[4]:.0%}" for ef, r in zip(efs, res[1:]))
                print(f"{i:>3}. {text[:40]:<42} {line}")
            print(f"\n── میانگین روی {len(questions)} سؤال (n={a.n}) ──")
            print(f"{'دقیق':<24}{statistics.mean(exact_times):>9.2f} ms")
            for ef in efs:
                print(f"{'HNSW ef_search=' + str(ef):<24}"
                      f"{statistics.mean(times[ef]):>9.2f} ms   "
                      f"recall میانگین {statistics.mean(sums[ef]):.0%}")
            return

        # ── حالت یک سؤال / تعاملی ──
        def one(text):
            qvec = embed(model, text)
            print(f"\nسؤال: {text}")
            show_top(conn, qvec, a.n, a.show)
            print_table(compare_one(conn, qvec, a.n, efs, reps=5), a.n)
            ok_h = uses_hnsw_index(conn, qvec, a.n, "hnsw", efs[0])
            ok_e = not uses_hnsw_index(conn, qvec, a.n, "exact")
            print(f"\nبررسی با EXPLAIN: حالت HNSW از ایندکس استفاده کرد: {'بله' if ok_h else 'نه!'}"
                  f" | حالت دقیق بدون ایندکس بود: {'بله' if ok_e else 'نه!'}")

        if a.question:
            one(a.question)
        else:
            while True:
                text = input("\nسؤال (برای خروج یک خط خالی): ").strip()
                if not text:
                    break
                one(text)


if __name__ == "__main__":
    main()