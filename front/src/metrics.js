export const RETRIEVAL_METRICS = {
  title: 'بازیابی — ۱۰۰۰ سؤال test',
  cards: [
    {label: 'Hit@1', value: '۰٫۸۴۵'},
    {label: 'Hit@3', value: '۰٫۹۱۸'},
    {label: 'Hit@10', value: '۰٫۹۵۳'},
    {label: 'MRR', value: '۰٫۸۸۳۸'},
  ],
  formula: [
    'Hit@k = #{ questions with rank ≤ k } / N',
    'Hit@1 = 845 / 1000 = 0.845',
    'Hit@3 = 918 / 1000 = 0.918',
    'Hit@10 = 953 / 1000 = 0.953',
    'MRR = (1/N) · Σ 1/rank = 883.8 / 1000 = 0.8838',
  ].join('\n'),
};

export const GENERATION_METRICS = {
  title: 'تولید پاسخ — ۵۰ سؤال نمونه',
  cards: [
    {label: 'جواب در متن بازیابی‌شده', value: '۴۸ از ۵۰'},
    {label: 'جواب در پاسخ مدل (تطبیق متنی خام)', value: '۴۴ از ۵۰'},
  ],
  formula: [
    'Context = #{ gold ∈ top-3 parents } / N',
    'Context = 48 / 50 = 0.96',
    'Answer = #{ gold ∈ LLM answer } / N',
    'Answer = 44 / 50 = 0.88',
  ].join('\n'),
};

export const IDK_METRICS = {
  title: 'نمی‌دانم — ۲۰ سؤال بی‌جواب',
  cards: [
    {label: 'سؤال‌های لحظه‌ای/شخصی', value: '۱۰ از ۱۰'},
    {label: 'دانش عمومی خارج از ایندکس', value: '۸ از ۱۰'},
  ],
  formula: [
    'Refusal = #{ idk answers } / #{ questions }',
    'Group A = 10 / 10 = 1.00',
    'Group B = 8 / 10 = 0.80',
  ].join('\n'),
};

export const SYSTEM_INFO = {
  title: 'سیستم',
  items: [
    'embedding: multilingual-e5-small (۳۸۴ بعد)',
    'دیتابیس: Postgres + pgvector با ایندکس HNSW',
    '۱۹۳۹ مقاله، ۵۰۶۵ parent، ۲۲۳۳۶ جمله',
    'مدل زبانی: gpt-4o-mini، k=3',
  ],
};

export const LIMITATIONS_INFO = {
  title: 'محدودیت‌ها',
  items: [
    'test فقط ۳۴ مقاله است و بخشی از آن در train هم هست.',
    'معیار پاسخ، تطبیق متنی خام و حد پایین است.',
    'در سنجش «نمی‌دانم» یک پاسخ با جزئیات بی‌پشتوانه دیده شد.',
  ],
};
