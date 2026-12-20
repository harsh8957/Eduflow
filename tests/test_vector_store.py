import pytest

from app.rag.vector_store import _build_hnsw_index_ddl


def test_hnsw_index_ddl_inlines_validated_integers():
    ddl = _build_hnsw_index_ddl(16, 64)

    assert "WITH (m = 16, ef_construction = 64)" in ddl
    assert ":m" not in ddl
    assert ":ef_construction" not in ddl


@pytest.mark.parametrize(
    ("m", "ef_construction"),
    [(0, 64), (-1, 64), (16, 0), (True, 64), ("invalid", 64)],
)
def test_hnsw_index_ddl_rejects_invalid_values(m, ef_construction):
    with pytest.raises(ValueError):
        _build_hnsw_index_ddl(m, ef_construction)
