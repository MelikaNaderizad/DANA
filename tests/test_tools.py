"""تست ابزارها: ماشین‌حساب، تبدیل تاریخ، فاصله‌ی سال. بدون شبکه و دیتابیس."""

from datetime import date

import pytest

from dana import tools
from dana.tools import calculator, date_convert, years_between


# ---------- calculator ----------

def test_calculator_basic():
    assert calculator("123*45") == 5535
    assert calculator("(1+2)*3") == 9
    assert calculator("2**10") == 1024
    assert calculator("-5+2") == -3


def test_calculator_float_results():
    assert calculator("10/4") == 2.5
    assert calculator("0.1+0.2") == 0.3  # گرد می‌شود
    assert calculator("10/5") == 2  # عدد صحیح‌نما ← int


def test_calculator_persian_digits_and_signs():
    assert calculator("۱۲۳×۴۵") == 5535


@pytest.mark.parametrize("bad", [
    "__import__('os')", "abs(-1)", "x+1", "1+", "", "1/0", "2**1000", "(-8)**0.5",
])
def test_calculator_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        calculator(bad)


# ---------- date_convert ----------

def test_persian_to_gregorian_full_date():
    assert date_convert(1400, "persian", "gregorian", 1, 1) == {
        "year": 2021, "month": 3, "day": 21,
        "calendar": "gregorian", "approximate": False,
    }


def test_gregorian_to_persian():
    r = date_convert(2026, "gregorian", "persian", 11, 30)
    assert (r["year"], r["month"], r["day"]) == (1405, 9, 9)


def test_islamic_year_only_is_approximate():
    r = date_convert(720, "islamic", "gregorian")
    assert (r["year"], r["month"], r["day"]) == (1320, 2, 20)
    assert r["approximate"] is True
    r = date_convert(725, "islamic", "gregorian")
    assert (r["year"], r["month"], r["day"]) == (1324, 12, 26)


def test_gregorian_to_islamic():
    r = date_convert(1320, "gregorian", "islamic", 1, 1)
    assert (r["year"], r["month"], r["day"]) == (719, 11, 11)


def test_same_calendar_returns_same_date():
    r = date_convert(1405, "persian", "persian", 9, 9)
    assert (r["year"], r["month"], r["day"]) == (1405, 9, 9)


def test_unknown_calendar():
    with pytest.raises(ValueError):
        date_convert(1400, "hijri", "gregorian")


def test_invalid_dates():
    with pytest.raises(ValueError):
        date_convert(1403, "persian", "gregorian", 13, 1)   # ماه ۱۳
    with pytest.raises(ValueError):
        date_convert(2025, "gregorian", "persian", 2, 30)   # ۳۰ فوریه


# ---------- years_between ----------

def test_years_year_only():
    assert years_between("1320", "2026") == 706


def test_years_full_dates_count_completed_years():
    assert years_between("1320-02-20", "2026-11-30") == 706
    assert years_between("1320-12-31", "2026-11-30") == 705  # هنوز به ۱۲/۳۱ نرسیده


def test_years_mixed_formats_use_year_difference():
    assert years_between("1320-12-31", "2026") == 706


def test_years_default_end_is_today(monkeypatch):
    monkeypatch.setattr(tools, "_today", lambda: date(2026, 11, 30))
    assert years_between("1320") == 706
    
def test_years_islamic_calendar():
    assert years_between("727", calendar="islamic") == 700

def test_years_end_before_start():
    with pytest.raises(ValueError):
        years_between("2026", "1320")


def test_years_bad_format():
    with pytest.raises(ValueError):
        years_between("2026/11/30")