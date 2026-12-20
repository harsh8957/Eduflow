import pytest

from app.core.utils import detect_file_type, detect_source_type, sanitize_filename


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("pdfs/notes.pdf", "notes.pdf"),
        ("..\\..\\evil.txt", "evil.txt"),
        ("  spaced.txt  ", "spaced.txt"),
        ("", "file"),
        ("..", "file"),
    ],
)
def test_sanitize_filename_strips_directories_and_empty_names(raw, expected):
    assert sanitize_filename(raw) == expected


def test_detect_file_type_and_source_type():
    assert detect_file_type("application/pdf", "lecture.pdf") == "pdf"
    assert detect_file_type("image/png", "diagram.png") == "image"
    assert detect_file_type(None, "notes.md") == "text"
    assert detect_file_type(None, "archive.zip") == "unknown"

    assert detect_source_type("lecture.pdf") == "pdf"
    assert detect_source_type("diagram.png") == "image"
    assert detect_source_type("notes.md") == "document"
