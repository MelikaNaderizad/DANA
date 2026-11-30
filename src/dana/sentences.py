import re

from hazm import sent_tokenize

_DOT = "\ue000"  # نشانهٔ موقت برای «نقطه‌ای که پایان جمله نیست»

_L = "\u0621-\u063a\u0641-\u064a\u067e\u0686\u0698\u06a9\u06af\u06cc\u06c0"  # حرف‌ها
_ZW = "\u200c\u200d"  # نیم‌فاصله و ZWJ (گاهی بین حرف و نقطه می‌آید)

# «حرف تنها + نقطه» (م. / پ. / ه‍. / ب.) و «الف.»؛ نقطه‌های پشت‌هم هم یکی حساب می‌شوند
_ABBR = re.compile(rf"(?<![{_L}\u200c])(?:الف|[{_L}])[{_ZW}]?\.+")
# «و ...» با فاصله
_AND_ELLIPSIS = re.compile(rf"(?<![{_L}\u200c])(و )(\.{{2,}})")


def fa_sent_tokenize(text: str) -> list[str]:
    text = _AND_ELLIPSIS.sub(lambda m: m.group(1) + _DOT * len(m.group(2)), text)
    text = _ABBR.sub(lambda m: m.group(0).replace(".", _DOT), text)
    return [s.replace(_DOT, ".") for s in sent_tokenize(text)]