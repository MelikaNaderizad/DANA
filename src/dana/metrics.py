"""معیارهای سنجش بازیابی: Hit@k و MRR.

ورودی همه‌ی تابع‌ها «لیست رتبه‌ها» است؛ برای هر سؤال یک عنصر:
    رتبه‌ی اولین parent درست (۱ = اولین نتیجه)، یا None اگر در نتایج نبود.
"""


def reciprocal_rank(rank): #رتبه وارونه
    """۱ ÷ رتبه؛ اگر جواب پیدا نشد (None) صفر."""
    if rank is None:
        return 0.0
    if rank < 1:
        raise ValueError("رتبه باید حداقل ۱ باشد")
    return 1.0 / rank


def hit_at_k(ranks, k):
    """کسری از سؤال‌ها که جوابشان در k نتیجه‌ی اول بود."""
    if not ranks:
        raise ValueError("لیست رتبه‌ها خالی است")
    if k < 1:
        raise ValueError("k باید حداقل ۱ باشد")
    hits = sum(1 for r in ranks if r is not None and r <= k)
    return hits / len(ranks)


def mrr(ranks):
    """میانگین ۱÷رتبه روی همه‌ی سؤال‌ها (پیدا نشده = ۰)."""
    if not ranks:
        raise ValueError("لیست رتبه‌ها خالی است")
    return sum(reciprocal_rank(r) for r in ranks) / len(ranks)


def compute_metrics(ranks, ks=(1, 3, 5, 10)):
    """همه‌ی معیارها در یک دیکشنری: {'Hit@1': ..., 'Hit@3': ..., 'MRR': ...}.

    توجه: بزرگ‌ترین k نباید از عمق جست‌وجو بیشتر باشد؛
    اگر فقط ۵ نتیجه آورده‌ای، Hit@10 معنی ندارد.
    """
    out = {f"Hit@{k}": hit_at_k(ranks, k) for k in ks}
    out["MRR"] = mrr(ranks)
    return out