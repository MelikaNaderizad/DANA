"""کل خط‌لوله‌ی ساخت دیتابیس را به ترتیب اجرا می‌کند (01 تا 05).

اجرا:
  python scripts/ingest.py                  # همه‌ی مرحله‌ها
  python scripts/ingest.py --from 4         # از مرحله‌ی 4 به بعد
  python scripts/ingest.py --from 4 --to 5  # فقط مرحله‌ی 4 و 5
  python scripts/ingest.py --list           # فقط فهرست مرحله‌ها
"""
import argparse
import os
import subprocess
import sys
import time

from dana.config import ROOT

PIPELINE = ROOT / "scripts" / "pipeline"


def find_steps():
    """فایل‌های NN_*.py را پیدا می‌کند و به شکل (شماره، مسیر) برمی‌گرداند."""
    steps = [(int(p.name[:2]), p) for p in PIPELINE.glob("[0-9][0-9]_*.py")]
    return sorted(steps)


def main():
    ap = argparse.ArgumentParser(description="اجرای پشت‌سرهم‌ی مرحله‌های ساخت دیتابیس")
    ap.add_argument("--from", dest="start", type=int, default=1, help="شروع از این مرحله")
    ap.add_argument("--to", dest="end", type=int, default=99, help="پایان در این مرحله")
    ap.add_argument("-k", type=int, default=10, help="تعداد همسایه‌ی هر parent (مرحله‌ی 05)")
    ap.add_argument("--list", action="store_true", help="فقط فهرست مرحله‌ها")
    ap.add_argument("--yes", action="store_true", help="بدون پرسیدن تأیید اجرا کن")
    a = ap.parse_args()

    steps = [(n, p) for n, p in find_steps() if a.start <= n <= a.end]
    if not steps:
        sys.exit("هیچ مرحله‌ای پیدا نشد.")

    print("مرحله‌ها:")
    for n, p in steps:
        print(f"  {n:02d}  {p.name}")
    if a.list:
        return
    if not a.yes and input("ادامه می‌دهی؟ (y/n) ").strip().lower() != "y":
        sys.exit("لغو شد.")

    extra = {5: ["-k", str(a.k)]}
    env = {**os.environ, "PYTHONUTF8": "1"}
    t_all = time.perf_counter()
    for n, p in steps:
        print(f"\n===== مرحله {n:02d}: {p.name} =====", flush=True)
        t0 = time.perf_counter()
        cmd = [sys.executable, str(p), *extra.get(n, [])]
        result = subprocess.run(cmd, cwd=ROOT, env=env)
        if result.returncode != 0:
            sys.exit(f"\nمرحله‌ی {n:02d} با خطا تمام شد (کد {result.returncode}). ادامه داده نشد.\n"
                     f"بعد از رفع خطا: python scripts/ingest.py --from {n}")
        print(f"----- مرحله {n:02d} تمام شد ({time.perf_counter() - t0:.0f} ثانیه)")
    print(f"\nهمه‌ی مرحله‌ها تمام شد ({time.perf_counter() - t_all:.0f} ثانیه).")


if __name__ == "__main__":
    main()