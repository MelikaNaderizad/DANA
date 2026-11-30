import os
from pathlib import Path

# ریشه پروژه: این فایل در src/dana/ است، پس دو پوشه بالاتر
ROOT = Path(__file__).resolve().parents[2]

DATA_RAW = ROOT / "data" / "raw"
# هر آزمایش می‌تواند پوشه‌ی داده‌ی خودش را داشته باشد (مسیر نسبت به ROOT):
#   $env:DANA_DATA_DIR = "data/processed/exp_chunk400"
DATA_PROCESSED = ROOT / os.getenv("DANA_DATA_DIR", "data/processed")