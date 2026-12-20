from app.rag import memory


class FakeCheckpointer:
    def __init__(self, exists: bool):
        self.exists = exists
        self.deleted: list[str] = []

    def get_tuple(self, config):
        return object() if self.exists else None

    def delete_thread(self, thread_id: str):
        self.deleted.append(thread_id)


def test_clear_session_returns_false_when_thread_is_missing(monkeypatch):
    checkpointer = FakeCheckpointer(exists=False)
    monkeypatch.setattr(memory, "_get_checkpointer", lambda: checkpointer)

    assert memory.clear_session("missing-session") is False
    assert checkpointer.deleted == []


def test_clear_session_deletes_existing_thread(monkeypatch):
    checkpointer = FakeCheckpointer(exists=True)
    monkeypatch.setattr(memory, "_get_checkpointer", lambda: checkpointer)

    assert memory.clear_session("user-1_session") is True
    assert checkpointer.deleted == ["user-1_session"]
