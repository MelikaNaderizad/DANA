"""آزمایش موقت: کتابخانه‌ی convertdate تاریخ‌ها را درست تبدیل می‌کند؟"""

from convertdate import gregorian, islamic, persian

# ۱ فروردین ۱۴۰۰ شمسی ← میلادی
print("persian 1400-1-1  ->", persian.to_gregorian(1400, 1, 1))
# امروز میلادی ← شمسی
print("gregorian 2026-11-30 ->", persian.from_gregorian(2026, 11, 30))
# سال‌های تولد حافظ در منبع: ۷۲۰ و ۷۲۵ قمری ← میلادی
print("islamic 720-1-1   ->", islamic.to_gregorian(720, 1, 1))
print("islamic 725-1-1   ->", islamic.to_gregorian(725, 1, 1))
# برعکس: ۱ ژانویه‌ی ۱۳۲۰ میلادی ← قمری
print("gregorian 1320-1-1 ->", islamic.from_gregorian(1320, 1, 1))