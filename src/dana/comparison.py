"""مقایسه‌ی گزارش‌های ارزیابی بازیابی (خروجی scripts/eval/evaluate_retrieval.py).

Hit@k و MRR از روی records ذخیره‌شده‌ی هر گزارش دوباره حساب می‌شوند، پس هر
گزارش فقط به «رتبه‌ی جواب برای هر سؤال» نیاز دارد.
"""
import json

from dana.metrics import hit_at_k, mrr


def load_report(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def ranks_by_id(report):
    """{id سؤال: رتبه یا None}؛ سؤال‌های خطادار نمی‌آیند."""
    return {r["id"]: r["expected_rank"] for r in report["records"] if "error" not in r}


def summary_row(report, ks=(1, 3, 5, 10)):
    """یک ردیف جدول: معیارها + هزینه‌ی متن (تقریبی: تعداد نتیجه × میانگین طول)."""
    ranks = list(ranks_by_id(report).values())
    row = {"label": report["label"]}
    for k in ks:
        row[f"Hit@{k}"] = hit_at_k(ranks, k)
    row["MRR"] = mrr(ranks)
    row["avg_parent_chars"] = report["avg_parent_chars"]
    row["chars_top3"] = 3 * report["avg_parent_chars"]
    row["hit3_per_1000_chars"] = hit_at_k(ranks, 3) / (row["chars_top3"] / 1000)
    return row


def paired_hits(report_a, report_b, k):
    """روی سؤال‌های مشترک: چند سؤال فقط در A و چند سؤال فقط در B در k نتیجه‌ی اول پیدا شد."""
    a, b = ranks_by_id(report_a), ranks_by_id(report_b)
    common = a.keys() & b.keys()

    def hit(rank):
        return rank is not None and rank <= k

    return {
        "n": len(common),
        "only_a": sum(1 for i in common if hit(a[i]) and not hit(b[i])),
        "only_b": sum(1 for i in common if hit(b[i]) and not hit(a[i])),
    }


def to_markdown(rows, ks=(1, 3, 5, 10)):
    cols = [f"Hit@{k}" for k in ks] + ["MRR"]
    head = ["تنظیم", *cols, "میانگین طول parent", "متن ۳ نتیجه (تقریبی)", "Hit@3 به‌ازای هر ۱۰۰۰ کاراکتر"]
    lines = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    for r in rows:
        cells = [r["label"]]
        cells += [f"{r[c]:.4f}" for c in cols]
        cells += [f"{r['avg_parent_chars']:.0f}", f"{r['chars_top3']:.0f}", f"{r['hit3_per_1000_chars']:.2f}"]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)