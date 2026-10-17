from pathlib import Path

# ریشه پروژه: این فایل در src/dana/ است، پس دو پوشه بالاتر
ROOT = Path(__file__).resolve().parents[2]

DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"