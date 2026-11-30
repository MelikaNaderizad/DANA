"""جدول مقایسه‌ی چند گزارش ارزیابی. گزارش اول مرجع (خط پایه) است.

اجرا:
    python scripts/eval/compare_reports.py reports/retrieval_baseline.json ^
        reports/retrieval_chunk400.json reports/retrieval_chunk1200.json
"""
import argparse

from dana.comparison import load_report, paired_hits, summary_row, to_markdown
from dana.config import ROOT


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reports", nargs="+", help="مسیر فایل‌های گزارش؛ اولی مرجع است")
    ap.add_argument("--out", default="reports/comparison.md")
    a = ap.parse_args()

    reports = [load_report(ROOT / p) for p in a.reports]
    parts = ["## جدول مقایسه\n", to_markdown([summary_row(r) for r in reports])]

    base = reports[0]
    parts.append(f"\n## مقایسه‌ی سؤال‌به‌سؤال با «{base['label']}»\n")
    parts.append("(تعداد سؤالی که فقط در یکی از دو تنظیم پیدا شد)\n")
    for other in reports[1:]:
        for k in (1, 3):
            p = paired_hits(base, other, k)
            parts.append(
                f"- Hit@{k}، {other['label']}: فقط در {base['label']} پیدا شد: {p['only_a']} | "
                f"فقط در {other['label']} پیدا شد: {p['only_b']} (از {p['n']} سؤال)"
            )

    text = "\n".join(parts) + "\n"
    print(text)
    out = ROOT / a.out
    out.write_text(text, encoding="utf-8")
    print("ذخیره شد:", out)


if __name__ == "__main__":
    main()