import argparse
import statistics
from pathlib import Path

from dana.embed import load_model
from dana.preprocess import normalize_text
from dana.search import load_index, search_timed
from dana.config import DATA_PROCESSED

CHUNKS = DATA_PROCESSED / "chunks.json"
EMB = DATA_PROCESSED / "embeddings.npy"

LINE = "─" * 70


def step(i, total, msg):
    print(f"[{i * 100 // total:3d}%] {msg}", flush=True)


def show(query, clean, results, t, k):
    print("\n" + LINE)
    print(f"سؤال: {query}")
    if clean != query:
        print(f"(بعد از نرمال‌سازی: {clean})")
    print(LINE)
    print(f"⏱  زمان کل پاسخ        : {t['total_ms']:8.1f} میلی‌ثانیه")
    print(f"   ├ بردار کردن سؤال   : {t['embed_ms']:8.1f} ms")
    print(f"   ├ جستجوی brute-force: {t['scan_ms']:8.1f} ms  (روی {t['n_chunks']} تکه)")
    print(f"   └ یافتن جمله‌ی پاسخ  : {t['answer_ms']:8.1f} ms")

    best = results[0]
    ans = best.get("answer")
    print("\n✅ پاسخ (مرتبط‌ترین جمله از بهترین تکه):")
    print(f"   {ans['sentence'] if ans else best['text'][:300]}")
    print(f"   منبع: «{best['title']}» | امتیاز تکه {best['score']:.3f}")

    print(f"\n📄 {k} تکه‌ی برتر:")
    for rank, r in enumerate(results, start=1):
        print(f"\n  #{rank} | امتیاز {r['score']:.3f} | مقاله: {r['title']} "
              f"(article_id={r['article_id']}, chunk_id={r['chunk_id']}, id={r['id']})")
        print("  " + r["text"][:400].replace("\n", " "))


def run_query(model, chunks, matrix, query, k, with_answer=True, quiet=False):
    clean = normalize_text(query)
    results, t = search_timed(model, clean, chunks, matrix, k=k, with_answer=with_answer)
    if not quiet:
        show(query, clean, results, t, k)
    return results, t


def run_batch(model, chunks, matrix, path, k, with_answer):
    queries = [q.strip() for q in Path(path).read_text(encoding="utf-8").splitlines() if q.strip()]
    totals = []
    for q in queries:
        results, t = run_query(model, chunks, matrix, q, k, with_answer)
        totals.append(t["total_ms"])
    print("\n" + LINE)
    print(f"خلاصه‌ی {len(totals)} سؤال:")
    print(f"  میانگین: {statistics.mean(totals):.1f} ms | میانه: {statistics.median(totals):.1f} ms "
          f"| کمترین: {min(totals):.1f} | بیشترین: {max(totals):.1f}")


def main():
    parser = argparse.ArgumentParser(description="جست‌وجوی معنایی brute-force روی تکه‌های ویکی‌پدیا (numpy، بدون دیتابیس)")
    parser.add_argument("query", nargs="?", help="سؤال؛ اگر ندهی حالت تعاملی باز می‌شود")
    parser.add_argument("-k", type=int, default=3, help="تعداد نتایج")
    parser.add_argument("--file", help="فایل متنی با یک سؤال در هر خط (برای آمار زمان)")
    parser.add_argument("--no-answer", action="store_true", help="جمله‌ی پاسخ را حساب نکن")
    args = parser.parse_args()
    with_answer = not args.no_answer

    step(1, 4, "بار کردن مدل e5 ...")
    model = load_model()
    step(2, 4, "بار کردن تکه‌ها و ماتریس بردارها ...")
    chunks, matrix = load_index(CHUNKS, EMB)
    step(3, 4, "گرم کردن مدل (اولین اجرا همیشه کندتر است) ...")
    run_query(model, chunks, matrix, "گرم‌کردن", 1, with_answer, quiet=True)
    step(4, 4, f"آماده: {len(chunks)} تکه، ماتریس {matrix.shape}")

    if args.file:
        run_batch(model, chunks, matrix, args.file, args.k, with_answer)
        return
    if args.query:
        run_query(model, chunks, matrix, args.query, args.k, with_answer)
        return

    while True:
        query = input("\nسؤال (برای خروج یک خط خالی بزن): ").strip()
        if not query:
            break
        run_query(model, chunks, matrix, query, args.k, with_answer)


if __name__ == "__main__":
    main()
