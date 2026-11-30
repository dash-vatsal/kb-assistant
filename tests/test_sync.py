"""T-016: sync status, retries with backoff, failure alerts."""
from collections import Counter
from kb import config, sync


class _Result:
    def __init__(self, row=None):
        self._row = row

    def fetchone(self):
        return self._row


class _FakeConn:
    def __init__(self):
        self.calls = []

    def execute(self, sql, params=None):
        self.calls.append((sql, params))
        if "INSERT INTO sync_runs" in sql:
            return _Result((1,))
        return _Result(None)


def _updates(conn):
    return [c for c in conn.calls if "UPDATE sync_runs" in c[0]]


def test_failing_connector_marks_run_failed_and_alerts(monkeypatch):
    def _boom(*a, **k):
        raise RuntimeError("boom")

    monkeypatch.setattr(sync, "_docs", _boom)
    alerts = []
    monkeypatch.setattr(sync, "alert", lambda msg: alerts.append(msg))
    monkeypatch.setattr(sync, "_sleep", lambda s: None)
    conn = _FakeConn()

    ok = sync.sync_container(conn, "confluence", "ENG")

    assert ok is False
    assert len(alerts) == 1
    updates = _updates(conn)
    assert len(updates) == 1
    assert "status='failed'" in updates[0][0]


def test_transient_failure_retries_then_succeeds(monkeypatch):
    calls = {"n": 0}

    def _flaky(*a, **k):
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("transient")
        return iter([]), True

    monkeypatch.setattr(sync, "_docs", _flaky)
    monkeypatch.setattr(sync, "run_connector", lambda *a, **k: Counter())
    alerts = []
    monkeypatch.setattr(sync, "alert", lambda msg: alerts.append(msg))
    sleeps = []
    monkeypatch.setattr(sync, "_sleep", lambda s: sleeps.append(s))
    conn = _FakeConn()

    ok = sync.sync_container(conn, "confluence", "ENG")

    assert ok is True
    assert calls["n"] == 3
    assert not alerts
    assert sleeps == [config.SYNC_RETRY_BACKOFF_SECONDS * 2**i for i in range(2)]
    updates = _updates(conn)
    assert len(updates) == 1
    assert "status='ok'" in updates[0][0]


def test_retries_exhausted_after_max_attempts(monkeypatch):
    calls = {"n": 0}

    def _always_fail(*a, **k):
        calls["n"] += 1
        raise RuntimeError("boom")

    monkeypatch.setattr(sync, "_docs", _always_fail)
    monkeypatch.setattr(sync, "alert", lambda msg: None)
    monkeypatch.setattr(sync, "_sleep", lambda s: None)
    conn = _FakeConn()

    ok = sync.sync_container(conn, "confluence", "ENG")

    assert ok is False
    assert calls["n"] == config.SYNC_RETRY_ATTEMPTS
