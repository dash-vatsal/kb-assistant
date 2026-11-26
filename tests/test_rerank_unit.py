"""T-031: reranker falls back safely and respects top_n."""
from kb import rerank


def _hits(n):
    return [{"title": f"t{i}", "heading_path": "h", "text": f"body {i}"} for i in range(n)]


def test_bad_json_falls_back_to_fused_order(monkeypatch):
    monkeypatch.setattr(rerank, "generate", lambda *a, **k: "not json at all")
    hits = _hits(5)
    assert rerank.rerank("q", hits, top_n=5) == hits


def test_top_n_respected_on_fallback(monkeypatch):
    monkeypatch.setattr(rerank, "generate", lambda *a, **k: "not json at all")
    hits = _hits(5)
    assert rerank.rerank("q", hits, top_n=2) == hits[:2]


def test_top_n_respected_on_success(monkeypatch):
    monkeypatch.setattr(rerank, "generate",
                         lambda *a, **k: '{"scores": [{"i": 0, "score": 1}, {"i": 1, "score": 9}, '
                                         '{"i": 2, "score": 5}, {"i": 3, "score": 0}, {"i": 4, "score": 2}]}')
    hits = _hits(5)
    assert [h["title"] for h in rerank.rerank("q", hits, top_n=2)] == ["t1", "t2"]


def test_single_hit_bypasses_model(monkeypatch):
    called = []
    monkeypatch.setattr(rerank, "generate", lambda *a, **k: called.append(1) or "{}")
    assert rerank.rerank("q", _hits(1), top_n=5) == _hits(1)
    assert not called
