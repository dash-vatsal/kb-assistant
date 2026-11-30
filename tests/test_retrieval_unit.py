"""T-030: rank-fusion ordering, pure logic (no database)."""
from kb import retrieval as R


class _Cur:
    def __init__(self, rows):
        self._rows = rows

    def fetchall(self):
        return self._rows


class _Conn:
    def __init__(self, rows):
        self.rows = rows

    def execute(self, sql, params=None):
        ids = params[1]
        return _Cur([self.rows[i] for i in ids])


def _row(i):
    return (i, f"d{i}", f"T{i}", f"https://x/{i}", None, "H", f"text {i}", 0.5)


def test_default_deny_returns_empty_without_touching_conn():
    def boom(*a, **k):
        raise AssertionError("conn must not be queried when groups is empty")
    conn = type("C", (), {"execute": boom})()
    assert R.hybrid_search(conn, "q", [], k=5) == []


def test_rank_fusion_combines_both_rankings(monkeypatch):
    monkeypatch.setattr(R, "embed", lambda q: [0.0])
    monkeypatch.setattr(R.config, "USE_HYBRID", True)
    # vector ranks 10 first; keyword ranks 20 first. RRF (k=60) weighted combination of both
    # puts 20 first (hit in both top ranks), then 10, then 30 -- not simply either input order.
    monkeypatch.setattr(R, "_vector", lambda conn, qv, groups, k: [(10,), (20,), (30,)])
    monkeypatch.setattr(R, "_keyword", lambda conn, question, groups, k: [(20,), (30,), (10,)])
    conn = _Conn({10: _row(10), 20: _row(20), 30: _row(30)})

    hits = R.hybrid_search(conn, "q", ["all-staff"], k=3)

    assert [h["chunk_id"] for h in hits] == [20, 10, 30]


def test_vector_only_order_when_hybrid_disabled(monkeypatch):
    monkeypatch.setattr(R, "embed", lambda q: [0.0])
    monkeypatch.setattr(R.config, "USE_HYBRID", False)
    monkeypatch.setattr(R, "_vector", lambda conn, qv, groups, k: [(10,), (20,), (30,)])

    def keyword_must_not_run(*a, **k):
        raise AssertionError("keyword search must not run when USE_HYBRID is False")
    monkeypatch.setattr(R, "_keyword", keyword_must_not_run)
    conn = _Conn({10: _row(10), 20: _row(20), 30: _row(30)})

    hits = R.hybrid_search(conn, "q", ["all-staff"], k=3)

    assert [h["chunk_id"] for h in hits] == [10, 20, 30]
