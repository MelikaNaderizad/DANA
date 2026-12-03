"""تست ابزارهای دانشی agent (search و article_get) بدون دیتابیس."""

import pytest

from dana.db_tools import make_knowledge_handlers


def test_article_get_returns_full_text_and_records_source():
    sources = []
    handlers = make_knowledge_handlers(
        search_fn=lambda q, k: [],
        article_fn=lambda pid: ("حافظ", "متن کامل مقاله"),
        sources=sources,
    )
    out = handlers["article_get"](7)
    assert out == "[1] حافظ (مقاله‌ی کامل): متن کامل مقاله"
    assert sources == [{"n": 1, "parent_id": 7, "title": "حافظ", "text": "متن کامل مقاله"}]


def test_article_get_unknown_parent_raises():
    handlers = make_knowledge_handlers(
        search_fn=lambda q, k: [],
        article_fn=lambda pid: None,  # یعنی در دیتابیس چنین parent ای نیست
        sources=[],
    )
    with pytest.raises(ValueError):
        handlers["article_get"](999)

def test_search_numbers_continue_across_calls():
    sources = []
    handlers = make_knowledge_handlers(
        search_fn=lambda q, k: [(1, "عنوان الف", "متن الف"), (2, "عنوان ب", "متن ب")],
        article_fn=lambda pid: ("عنوان ج", "متن ج"),
        sources=sources,
    )
    handlers["search"]("سؤال", 2)
    out = handlers["article_get"](1)
    assert out.startswith("[3]")