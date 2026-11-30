"""ارزیابی بازیابی: خواندن سؤال‌ها، پیدا کردن رتبه‌ی جواب، اجرای حلقه‌ی سنجش.

search_fn از بیرون می‌آید (تابعی که سؤال و k می‌گیرد و لیست نتایج را برمی‌گرداند)
تا این ماژول به دیتابیس وابسته نباشد و بدون Postgres هم تست شود.
هر نتیجه یک دیکشنری با کلیدهای rank, parent_id, parent_text (و ...) است.
"""
from dana.data import load_squad
from dana.metrics import compute_metrics
from dana.preprocess import normalize_text


def load_questions(path):
    """سؤال‌های فایل SQuAD (مثل data/raw/test.json) را به لیست ساده تبدیل می‌کند.

    خروجی: [{"id", "question", "expected": [متن جواب‌ها]}].
    سؤالی که هیچ جواب غیرخالی ندارد کنار گذاشته می‌شود، چون قابل سنجش نیست.
    """
    questions = []
    for article in load_squad(path):
        for para in article["paragraphs"]:
            for qa in para["qas"]:
                answers = [a["text"] for a in qa["answers"] if a["text"].strip()]
                if not answers:
                    continue
                questions.append(
                    {"id": qa["id"], "question": qa["question"], "expected": answers}
                )
    return questions


def find_expected_rank(expected, results):
    """رتبه‌ی اولین نتیجه‌ای که جواب مورد انتظار داخل متنش هست؛ اگر نبود None."""
    answers = [expected] if isinstance(expected, str) else expected
    answers = [normalize_text(x) for x in answers]
    answers = [x for x in answers if x]               # جواب خالی را کنار بگذار
    for r in results:
        text = normalize_text(r["parent_text"])
        if any(x in text for x in answers):
            return r["rank"]
    return None


def rows_to_results(rows):
    """ردیف‌های خروجی search_pg.search را به لیست دیکشنری با rank تبدیل می‌کند."""
    return [
        {
            "rank": rank,
            "score": float(best),
            "title": title,
            "parent_id": pid,
            "n_hits": n,
            "best_sentence": sent,
            "parent_text": text,
        }
        for rank, (pid, title, text, best, n, sent) in enumerate(rows, 1)
    ]


def evaluate(search_fn, questions, k=10, ks=(1, 3, 5, 10)):
    """همه‌ی سؤال‌ها را با search_fn(question, k) جست‌وجو و Hit@k و MRR را حساب می‌کند.

    سؤالی که جست‌وجویش خطا بدهد از معیارها بیرون می‌ماند (نه اینکه «پیدا نشد» حساب
    شود) و در n_errors شمرده می‌شود، تا عدد نهایی بی‌صدا خراب نشود.

    avg_parent_chars میانگین طول parent های برگشتی است؛ هزینه‌ی متنی که به مدل زبانی
    می‌رسد (parent بزرگ‌تر راحت‌تر جواب را در خود دارد، پس Hit@k را باید کنار آن خواند).
    """
    if max(ks) > k:
        raise ValueError(f"بزرگ‌ترین k در ks ({max(ks)}) از عمق جست‌وجو ({k}) بیشتر است")

    records, ranks = [], []
    total_chars, n_results = 0, 0     # برای میانگین طول parent های برگشتی
    for item in questions:
        rec = {"id": item["id"], "question": item["question"]}
        try:
            results = search_fn(item["question"], k)
        except Exception as e:
            rec["error"] = str(e)
            records.append(rec)
            continue
        total_chars += sum(len(r["parent_text"]) for r in results)
        n_results += len(results)
        rank = find_expected_rank(item["expected"], results)
        rec["expected_rank"] = rank
        rec["top_parent_ids"] = [r["parent_id"] for r in results]
        records.append(rec)
        ranks.append(rank)

    return {
        "n_questions": len(questions),
        "n_evaluated": len(ranks),
        "n_errors": len(questions) - len(ranks),
        "k": k,
        "avg_parent_chars": total_chars / n_results if n_results else 0.0,
        "metrics": compute_metrics(ranks, ks),
        "records": records,
    }