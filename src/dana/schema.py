"""خواندن schema.sql با بُعد دلخواه (به‌جای ۳۸۴ ثابت)."""
from dana.config import ROOT

DEFAULT_DIM = 384  # عددی که داخل schema.sql نوشته شده


def load_schema(dim: int = DEFAULT_DIM) -> str:
    """متن schema.sql را برمی‌گرداند و vector(384) را با vector(dim) عوض می‌کند."""
    text = (ROOT / "schema.sql").read_text(encoding="utf-8")
    return text.replace(f"vector({DEFAULT_DIM})", f"vector({dim})")