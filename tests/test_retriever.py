from langchain_core.documents import Document

from app.rag.retriever import HybridRetriever, _dedup_key


def test_dedup_key_collapses_same_page_but_keeps_distinct_pageless_chunks():
    same_page_a = Document(
        page_content="alpha",
        metadata={"file_name": "slides.pdf", "page_number": 2},
    )
    same_page_b = Document(
        page_content="beta",
        metadata={"file_name": "slides.pdf", "page_number": 2},
    )
    pageless_a = Document(
        page_content="alpha",
        metadata={"file_name": "notes.txt", "page_number": None},
    )
    pageless_b = Document(
        page_content="beta",
        metadata={"file_name": "notes.txt", "page_number": None},
    )

    assert _dedup_key(same_page_a) == _dedup_key(same_page_b)
    assert _dedup_key(pageless_a) != _dedup_key(pageless_b)


def test_expand_context_does_not_mutate_source_document():
    metadata = {
        "file_name": "notes.txt",
        "page_number": 1,
        "context_before": "previous",
        "context_after": "next",
    }
    doc = Document(page_content="body", metadata=dict(metadata))

    [expanded] = HybridRetriever._expand_context([doc])

    assert expanded.page_content == "previous\n\nbody\n\nnext"
    assert doc.metadata == metadata
    assert "context_before" not in expanded.metadata
    assert "context_after" not in expanded.metadata
