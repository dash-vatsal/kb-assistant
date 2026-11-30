"""API tests with the database and answer layer mocked."""
from contextlib import contextmanager
import pytest
from fastapi.testclient import TestClient
from kb import api, config


class _Cur:
    def __init__(self, row): self.row = row
    def fetchone(self): return self.row
    def fetchall(self): return [self.row] if self.row else []


class FakeConn:
    def __init__(self, user_exists=True): self.user_exists = user_exists
    def execute(self, *a, **k): return _Cur((1,) if self.user_exists else None)
    def __enter__(self): return self
    def __exit__(self, *a): return False


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api, "connect", lambda: FakeConn())
    monkeypatch.setattr(api, "answer_question",
                        lambda conn, q, u: {"query_id": 1, "found": False, "answer": "x", "citations": [], "_hits": []})
    api.limiter._hits.clear()
    return TestClient(api.app)


H = {"X-Api-Key": config.API_KEY, "X-User-Id": "alice_a"}


def test_bad_key_rejected(client):
    assert client.post("/ask", json={"question": "hi"}, headers={**H, "X-Api-Key": "nope"}).status_code == 401


def test_unknown_user_rejected(client, monkeypatch):
    monkeypatch.setattr(api, "connect", lambda: FakeConn(user_exists=False))
    assert client.post("/ask", json={"question": "hi"}, headers=H).status_code == 403


def test_internal_fields_hidden(client):
    body = client.post("/ask", json={"question": "hi"}, headers=H).json()
    assert "_hits" not in body and body["found"] is False


def test_rate_limit(client):
    codes = [client.post("/ask", json={"question": "hi"}, headers=H).status_code for _ in range(22)]
    assert codes[:20] == [200] * 20 and codes[20] == 429


def test_feedback_rating_validated(client):
    assert client.post("/feedback", json={"query_id": 1, "rating": 5}, headers=H).status_code == 422


class _MultiCur:
    def __init__(self, rows):
        self._rows = rows

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return self._rows


class _HistoryConn:
    """user-exists check passes; the history query itself returns `rows`."""
    def __init__(self, rows=(), user_exists=True):
        self.rows = rows
        self.user_exists = user_exists
        self.queries = []

    def execute(self, sql, params=None):
        self.queries.append((sql, params))
        if "FROM users" in sql:
            return _MultiCur([(1,)] if self.user_exists else [])
        return _MultiCur(list(self.rows))

    def __enter__(self): return self
    def __exit__(self, *a): return False


def test_history_bad_key_rejected(client):
    assert client.get("/history", headers={**H, "X-Api-Key": "nope"}).status_code == 401


def test_history_unknown_user_rejected(client, monkeypatch):
    monkeypatch.setattr(api, "connect", lambda: _HistoryConn(user_exists=False))
    assert client.get("/history", headers=H).status_code == 403


def test_history_limit_out_of_range_rejected(client, monkeypatch):
    monkeypatch.setattr(api, "connect", lambda: _HistoryConn(rows=[]))
    assert client.get("/history", params={"limit": 0}, headers=H).status_code == 422
    assert client.get("/history", params={"limit": 500}, headers=H).status_code == 422


def test_history_returns_own_entries_with_rating_joined(client, monkeypatch):
    rows = [(1, "2026-11-30T00:00:00Z", "q1", "a1", True, 1),
            (2, "2026-11-29T00:00:00Z", "q2", "a2", False, None)]
    monkeypatch.setattr(api, "connect", lambda: _HistoryConn(rows=rows))

    body = client.get("/history", headers=H).json()

    assert body == [
        {"query_id": 1, "ts": "2026-11-30T00:00:00Z", "question": "q1", "answer": "a1", "found": True, "rating": 1},
        {"query_id": 2, "ts": "2026-11-29T00:00:00Z", "question": "q2", "answer": "a2", "found": False, "rating": None},
    ]
    for entry in body:
        assert "returned_chunk_ids" not in entry and "returned_doc_ids" not in entry


def test_history_scoped_to_requesting_user(client, monkeypatch):
    conn = _HistoryConn(rows=[])
    monkeypatch.setattr(api, "connect", lambda: conn)

    client.get("/history", headers=H)

    history_query = [q for q in conn.queries if "FROM query_log" in q[0]][0]
    assert history_query[1][0] == H["X-User-Id"]
