from dana.preprocess import normalize_text


def test_arabic_letters_become_persian():
    assert normalize_text("علي") == "علی"
    assert normalize_text("كتاب") == "کتاب"


def test_space_after_mi_becomes_half_space():
    assert normalize_text("می کنند") == "می\u200cکنند"


def test_double_space_becomes_single():
    assert normalize_text("الف  ب") == "الف ب"