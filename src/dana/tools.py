"""ابزارهای دستیار: توابع خالص (بدون LLM و دیتابیس) که مدل می‌تواند صدا بزند.

این فایل فقط محاسبه می‌کند. خطای ورودی را با ValueError و پیام فارسی می‌دهیم
تا بعداً به‌عنوان نتیجه‌ی ابزار به مدل برگردد و بتواند ورودی را اصلاح کند.
"""

import ast
import operator
from datetime import date

from convertdate import islamic, persian

# رقم‌های فارسی و عربی و علامت‌های × و ÷ ← معادل ASCII
_TRANSLATION = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩×÷", "01234567890123456789*/")

# فقط همین عملگرها مجازند؛ هر چیز دیگر (اسم، تابع، ...) رد می‌شود
_BINARY_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg} #مثبت و منفی با - و + فرق داره

MAX_EXPONENT = 100  # جلوگیری از توان‌های غول‌پیکر
MAX_EXPRESSION_LENGTH = 200
CALENDARS = ("persian", "gregorian", "islamic")


def _to_ascii(text: str) -> str:
    """رقم‌های فارسی/عربی و × ÷ را به معادل ASCII برمی‌گرداند."""
    return str(text).translate(_TRANSLATION)


def _eval_node(node):
    """یک گره‌ی درخت ریاضی را حساب می‌کند؛ فقط عدد و عملگرهای مجاز."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
            and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise ValueError(f"توان بزرگ‌تر از {MAX_EXPONENT} مجاز نیست")
        return _BINARY_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("فقط عدد و + - * / // % ** و پرانتز مجاز است")


def calculator(expression: str) -> int | float:
    """یک عبارت ریاضی را امن حساب می‌کند؛ مثلاً "123*45" ← 5535."""
    text = _to_ascii(expression).strip()
    if not text or len(text) > MAX_EXPRESSION_LENGTH:
        raise ValueError("عبارت خالی یا بیش از حد طولانی است")
    try:
        tree = ast.parse(text, mode="eval")
        result = _eval_node(tree.body)
    except SyntaxError:
        raise ValueError("عبارت ریاضی نامعتبر است") from None
    except ZeroDivisionError:
        raise ValueError("تقسیم بر صفر") from None
    except OverflowError:
        raise ValueError("عدد بیش از حد بزرگ است") from None
    if not isinstance(result, (int, float)):
        raise ValueError("نتیجه عدد حقیقی نیست")
    if isinstance(result, float):
        return int(result) if result.is_integer() else round(result, 10)
    return result


def _to_gregorian(calendar: str, year: int, month: int, day: int) -> tuple:
    """تاریخ یک تقویم را به میلادی (y, m, d) برمی‌گرداند."""
    if calendar == "gregorian":
        return (year, month, day)
    module = persian if calendar == "persian" else islamic
    return module.to_gregorian(year, month, day)


def _from_gregorian(calendar: str, year: int, month: int, day: int) -> tuple:
    """تاریخ میلادی را به تقویم دلخواه (y, m, d) برمی‌گرداند."""
    if calendar == "gregorian":
        return (year, month, day)
    module = persian if calendar == "persian" else islamic
    return module.from_gregorian(year, month, day)


def date_convert(
    year: int, from_calendar: str, to_calendar: str,
    month: int | None = None, day: int | None = None,
) -> dict:
    """تاریخ را بین persian (شمسی)، gregorian (میلادی) و islamic (قمری) تبدیل می‌کند.

    اگر ماه یا روز داده نشود، اول سال (۱/۱) تبدیل می‌شود و approximate=True است.
    """
    for name in (from_calendar, to_calendar):
        if name not in CALENDARS:
            raise ValueError(f"تقویم باید یکی از {CALENDARS} باشد، نه {name!r}")
    approximate = month is None or day is None
    month = 1 if month is None else month
    day = 1 if day is None else day
    if not (1 <= month <= 12 and 1 <= day <= 31):
        raise ValueError("ماه باید ۱ تا ۱۲ و روز ۱ تا ۳۱ باشد")
    if from_calendar == "gregorian":
        date(year, month, day)  # تاریخ ناموجود (مثل ۳۰ فوریه) ValueError می‌دهد

    greg = _to_gregorian(from_calendar, year, month, day)
    # رفت‌وبرگشت: اگر برگشتن همان تاریخ را ندهد، تاریخ در تقویم مبدأ وجود ندارد
    if _from_gregorian(from_calendar, *greg) != (year, month, day):
        raise ValueError("این تاریخ در تقویم مبدأ وجود ندارد")
    y, m, d = _from_gregorian(to_calendar, *greg)
    return {"year": y, "month": m, "day": d,
            "calendar": to_calendar, "approximate": approximate}


def _today() -> date:
    """تاریخ امروز؛ جدا نوشته شده تا در تست بتوان آن را ثابت کرد."""
    return date.today()


def _parse_date(text: str) -> tuple:
    """"YYYY" یا "YYYY-MM-DD" (میلادی) ← (سال, ماه یا None, روز یا None)."""
    parts = _to_ascii(text).strip().split("-")
    if len(parts) == 1:
        return int(parts[0]), None, None
    if len(parts) == 3:
        return int(parts[0]), int(parts[1]), int(parts[2])
    raise ValueError("تاریخ باید به شکل YYYY یا YYYY-MM-DD (میلادی) باشد")

def _to_gregorian_parts(parts: tuple, calendar: str) -> tuple:
    """(سال, ماه, روز) در تقویم داده‌شده ← همان سه‌تایی در میلادی."""
    y, m, d = parts
    if calendar == "gregorian":
        return y, m, d
    result = date_convert(y, calendar, "gregorian", m, d)
    if m is None or d is None:
        return result["year"], None, None
    return result["year"], result["month"], result["day"]

def years_between(start: str, end: str | None = None, calendar: str = "gregorian") -> int:
    """فاصله‌ی دو تاریخ میلادی به سال. اگر end نباشد، امروز.

    اگر هر دو تاریخ کامل باشند، سال‌های کامل‌شده شمرده می‌شود (مثل سن)؛
    وگرنه فقط تفاضل سال‌ها.
    """
    end = end or None
    y1, m1, d1 = _to_gregorian_parts(_parse_date(start), calendar)  
    if end is None:
        today = _today()
        y2, m2, d2 = today.year, today.month, today.day
    else:
        y2, m2, d2 = _to_gregorian_parts(_parse_date(end), calendar)
    if (y2, m2 or 1, d2 or 1) < (y1, m1 or 1, d1 or 1):
        raise ValueError("تاریخ پایان قبل از تاریخ شروع است")
    years = y2 - y1
    if None not in (m1, d1, m2, d2) and (m2, d2) < (m1, d1):
        years -= 1
    return years