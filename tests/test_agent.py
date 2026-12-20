from types import SimpleNamespace

from app.rag.agent import _extract_final_answer, _normalize_content


def test_normalize_content_handles_strings_lists_and_dicts():
    assert _normalize_content("hello") == "hello"
    assert _normalize_content([{"type": "text", "text": "a"}, "b"]) == "ab"
    assert _normalize_content({"content": "c"}) == "c"
    assert _normalize_content(None) == ""


def test_extract_final_answer_skips_tool_and_empty_messages():
    messages = [
        SimpleNamespace(content="earlier answer"),
        SimpleNamespace(content=[{"type": "text", "text": "final"}]),
        SimpleNamespace(content="", role="tool"),
        SimpleNamespace(content="tool output", tool_call_id="call-1"),
    ]

    assert _extract_final_answer(messages) == "final"
