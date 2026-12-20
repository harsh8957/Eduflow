import pytest
from langchain_core.documents import Document

from app.processing.semantic_merger import SemanticMerger


def test_chunks_share_stable_source_id_fallback():
    merger = SemanticMerger(chunk_size=20, chunk_overlap=0)
    docs = merger.merge_and_chunk(
        [
            Document(
                page_content="alpha beta gamma delta epsilon zeta eta theta",
                metadata={"file_name": "notes.txt"},
            )
        ]
    )

    assert len(docs) > 1
    assert {doc.metadata["source_id"] for doc in docs} == {"notes.txt"}
    assert all(doc.metadata["file_name"] == "notes.txt" for doc in docs)


def test_chunks_include_prefix_and_neighbour_context():
    merger = SemanticMerger(chunk_size=20, chunk_overlap=0)
    docs = merger.merge_and_chunk(
        [
            Document(
                page_content="alpha beta gamma delta epsilon zeta eta theta",
                metadata={"file_name": "data.txt", "source_id": "file-1"},
            )
        ]
    )

    assert docs[0].page_content.startswith("[From data.txt] ")
    assert docs[0].metadata["context_before"] == ""
    assert docs[0].metadata["context_after"]
    assert docs[-1].metadata["context_after"] == ""


@pytest.mark.parametrize(
    ("chunk_size", "chunk_overlap"),
    [(0, 0), (-1, 0), (100, -1), (100, 100), (100, 150)],
)
def test_invalid_chunk_settings_are_rejected(chunk_size, chunk_overlap):
    with pytest.raises(ValueError):
        SemanticMerger(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
