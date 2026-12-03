"""توضیح ابزارها برای مدل (همان «منو») و نگاشت اسم ← تابع.

مدل فقط از روی این توضیح‌ها ابزار انتخاب می‌کند؛ پس دقیق نوشته شده‌اند.
"""

from dana.tools import calculator, date_convert, years_between

PURE_TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": (
                "یک عبارت ریاضی را دقیق حساب می‌کند. عملگرها: + - * / // % ** و پرانتز. "
                "برای هر محاسبه‌ای، حتی ساده، از این ابزار استفاده کن و خودت حساب نکن."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "مثلاً 123*45"}
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "date_convert",
            "description": (
                "تقویمِ start و end؛ پیش‌فرض gregorian. قمری یا هجری قمری = islamic، شمسی = persian. اگر نوع تقویم را نمی‌دانی، حدس نزن."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "year": {"type": "integer"},
                    "from_calendar": {"type": "string", "enum": ["persian", "gregorian", "islamic"]},
                    "to_calendar": {"type": "string", "enum": ["persian", "gregorian", "islamic"]},
                    "month": {"type": "integer", "description": "اختیاری، ۱ تا ۱۲"},
                    "day": {"type": "integer", "description": "اختیاری، ۱ تا ۳۱"},
                },
                "required": ["year", "from_calendar", "to_calendar"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "years_between",
            "description": (
                "فاصله‌ی یک تاریخ (start) تا امروز را به سال می‌دهد. start به شکل YYYY یا "
                "YYYY-MM-DD است و در تقویم calendar است. اگر تاریخ در متن شمسی یا قمری (هجری) "
                "بود، همان را بده و calendar را persian یا islamic بگذار؛ سال را خودت به "
                "میلادی تبدیل نکن. تاریخ امروز را نده، خود ابزار می‌داند."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "start": {"type": "string", "description": "مثلاً 1320 یا 1320-02-20"},
                    "calendar": {"type": "string", "enum": ["persian", "gregorian", "islamic"],
                    "description": "تقویمِ start و end؛ پیش‌فرض gregorian"},
                },
                "required": ["start"],
            },
        },
    },
]

# اسم ابزار ← تابعی که اجرا می‌شود (اسم‌ها باید با بالا یکی باشند)
PURE_HANDLERS = {
    "calculator": calculator,
    "date_convert": date_convert,
    "years_between": years_between,
}

KNOWLEDGE_TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "search",
            "description": (
                "در ایندکس ویکی‌پدیای فارسی جست‌وجو می‌کند و چند متن مرتبط را با شماره‌ی "
                "منبع [n] و parent_id برمی‌گرداند. برای هر سؤال دانشی اول از این ابزار استفاده کن."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "عبارت جست‌وجو، مثلاً سؤال کاربر"},
                    "k": {"type": "integer", "description": "تعداد متن‌ها، ۱ تا ۵ (پیش‌فرض ۳)"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "article_get",
            "description": (
                "متن کامل مقاله‌ای را که یک parent_id (از نتیجه‌ی search) به آن تعلق دارد "
                "برمی‌گرداند. فقط وقتی لازم است که متن‌های search برای جواب کافی نیستند "
                "یا کاربر خلاصه یا متن کامل مقاله را می‌خواهد."
            ),
            "parameters": {
                "type": "object",
                "properties": {"parent_id": {"type": "integer"}},
                "required": ["parent_id"],
            },
        },
    },
]