export const RETRIEVAL_METRICS = {
  title: "بازیابی — ۱۰۰۰ سؤال test",
  cards: [
    { label: "Hit@1", value: "۰٫۸۴۵" },
    { label: "Hit@3", value: "۰٫۹۱۸" },
    { label: "Hit@10", value: "۰٫۹۵۳" },
    { label: "MRR", value: "۰٫۸۸۳۸" },
  ],
  formula: [
    "Hit@k = #{ questions with rank ≤ k } / N",
    "Hit@1 = 845 / 1000 = 0.845",
    "Hit@3 = 918 / 1000 = 0.918",
    "Hit@10 = 953 / 1000 = 0.953",
    "MRR = (1/N) · Σ 1/rank = 883.8 / 1000 = 0.8838",
  ].join("\n"),
};

export const GENERATION_METRICS = {
  title: "تولید پاسخ — سؤال‌های train",
  cards: [
    { label: "دستیار با ابزار (۲۰۰ سؤال)", value: "۱۵۸ از ۲۰۰" },
    { label: "RAG ساده (۱۳۴۵ سؤال)", value: "۸۰٫۱٪" },
    { label: "جواب در متن بازیابی‌شده (۱۳۴۵ سؤال)", value: "۹۰٫۶٪" },
  ],
  formula: [
    "Answer = #{ gold ∈ LLM answer } / N",
    "Agent = 158 / 200 = 0.79",
    "Simple RAG = 1077 / 1345 = 0.801",
    "Context = #{ gold ∈ top-3 parents } / N = 1218 / 1345 = 0.906",
  ].join("\n"),
};

export const FAITHFULNESS_METRICS = {
  title: "وفاداری به منبع — LLM-as-judge",
  cards: [
    { label: "پاسخ‌های وفادار", value: "۱۷۵ از ۱۷۵" },
    { label: "کنترل داور: رد پاسخ جابه‌جاشده", value: "۳۰ از ۳۰" },
    { label: "کنترل داور: رد عدد دستکاری‌شده", value: "۲۵ از ۳۰" },
  ],
  formula: [
    "Faithfulness = #{ judged faithful } / #{ non-idk answers }",
    "Faithfulness = 175 / 175   (200 questions, 25 idk excluded)",
    "Judge control: swapped = 30 / 30, changed numbers = 25 / 30",
  ].join("\n"),
};

export const IDK_METRICS = {
  title: "نمی‌دانم — ۲۰ سؤال بیرون از پایگاه دانش",
  cards: [
    { label: "سؤال‌های لحظه‌ای/شخصی", value: "۱۰ از ۱۰" },
    { label: "دانش عمومی خارج از ایندکس", value: "۹ از ۱۰" },
  ],
  formula: [
    "Refusal = #{ idk answers } / #{ questions }",
    "Group A = 10 / 10 = 1.00",
    "Group B = 9 / 10 = 0.90",
  ].join("\n"),
};

export const SYSTEM_INFO = {
  title: "سیستم",
  items: [
    "embedding: multilingual-e5-small (۳۸۴ بعد)",
    "دیتابیس: Postgres + pgvector با ایندکس HNSW",
    "۱۹۳۹ مقاله، ۵۰۶۵ parent، ۲۲۳۳۶ جمله",
    "مدل زبانی: gpt-4o-mini، k=3",
  ],
};

export const LIMITATIONS_INFO = {
  title: "محدودیت‌ها",
  items: [
    "test فقط ۳۴ مقاله است و بخشی از آن در train هم هست.",
    "معیار پاسخ، تطبیق متنی خام و حد پایین است.",
    "داور وفاداری هم یک LLM است و وفاداری به معنی درست بودن پاسخ نیست.",
    "دقت و وفاداری دستیار پیش از افزودن article_get سنجیده شده‌اند.",
  ],
};
