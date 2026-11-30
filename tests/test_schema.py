from dana.schema import load_schema


def test_default_keeps_384():
    sql = load_schema()
    assert sql.count("vector(384)") == 2


def test_dim_is_replaced_everywhere():
    sql = load_schema(768)
    assert sql.count("vector(768)") == 2
    assert "vector(384)" not in sql
    