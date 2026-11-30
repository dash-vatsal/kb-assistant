"""Unit tests for the answer gates. No database or Bedrock: everything external is mocked."""
import json
from datetime import datetime, timezone
import pytest
from kb import answer as A


def _hit(i, sim=0.8, ts=datetime(2026, 11, 1, tzinfo=timezone.utc)):
    return {"chunk_id": i, "doc_id": f"d{i}", "title": f"Doc {i}", "url": f"https://x/{i}", "last_updated": ts,
            "heading_path": "H", "text": f"text {i}", "sim": sim, "rrf": 0.1}


@pytest.fixture
def wire(monkeypatch):
    state = {"hits": [_hit(1), _hit(2)], "model": json.dumps({"found": True, "answer": "Yes [1]", "citations": [1]})}
    monkeypatch.setattr(A, "user_groups", lambda conn, uid: ["all-staff"])
    monkeypatch.setattr(A, "hybrid_search", lambda conn, q, g: state["hits"])
    monkeypatch.setattr(A, "rerank", lambda q, h, n: h)
    monkeypatch.setattr(A, "generate", lambda system, user, **kw: state["model"])
    monkeypatch.setattr(A, "log_query", lambda *a, **k: 1)
    return state


def test_happy_path_returns_valid_citation(wire):
    r = A.answer_question(None, "q", "u")
    assert r["found"] and [c["n"] for c in r["citations"]] == [1]


def test_no_hits_is_not_found(wire):
    wire["hits"] = []
    assert not A.answer_question(None, "q", "u")["found"]


def test_low_similarity_is_not_found(wire):
    wire["hits"] = [_hit(1, sim=0.05)]
    r = A.answer_question(None, "q", "u")
    assert not r["found"] and r["_note"] == "below_similarity_threshold"


def test_answer_without_valid_citation_is_not_found(wire):
    wire["model"] = json.dumps({"found": True, "answer": "Yes [9]", "citations": [9]})
    assert not A.answer_question(None, "q", "u")["found"]


def test_model_says_not_found(wire):
    wire["model"] = json.dumps({"found": False, "answer": "", "citations": []})
    assert not A.answer_question(None, "q", "u")["found"]


def test_garbage_model_output_is_not_found(wire):
    wire["model"] = "I think the answer is..."
    r = A.answer_question(None, "q", "u")
    assert not r["found"] and r["_note"] == "unparseable_model_output"


def _model(wire, **data):
    wire["model"] = json.dumps({"found": True, "answer": "Yes [1]", "citations": [1], **data})
    return A.answer_question(None, "q", "u")


def test_only_invalid_inline_markers_is_not_found(wire):
    r = _model(wire, answer="Yes [9]", citations=[1])
    assert not r["found"] and r["answer"] == A.config.NOT_FOUND_MESSAGE


def test_answer_without_inline_marker_is_not_found(wire):
    assert not _model(wire, answer="Yes", citations=[1])["found"]


def test_mixed_valid_and_invalid_citations_keeps_valid(wire):
    r = _model(wire, answer="Laptops ship on day one [1]. Badges too [9].", citations=[1, 9])
    assert r["found"] and [c["n"] for c in r["citations"]] == [1]
    assert "[9]" not in r["answer"] and "[1]" in r["answer"]


def test_grouped_markers_drop_invalid_ids(wire):
    r = _model(wire, answer="Both say so [1, 9, 2].", citations=[1, 2, 9])
    assert r["found"] and [c["n"] for c in r["citations"]] == [1, 2]
    assert "9" not in r["answer"]


@pytest.mark.parametrize("found", ["false", "true", 1, None])
def test_found_must_be_boolean_true(wire, found):
    assert not _model(wire, found=found)["found"]


@pytest.mark.parametrize("citations", ["12", 1, None, {"1": 1}])
def test_citations_must_be_a_list(wire, citations):
    assert not _model(wire, citations=citations)["found"]


@pytest.mark.parametrize("answer", ["", "   ", None, 42, ["Yes [1]"]])
def test_missing_or_empty_answer_is_not_found(wire, answer):
    assert not _model(wire, answer=answer)["found"]


def test_missing_answer_key_does_not_crash(wire):
    wire["model"] = json.dumps({"found": True, "citations": [1]})
    assert not A.answer_question(None, "q", "u")["found"]


def test_returned_citations_match_inline_markers(wire):
    r = _model(wire, answer="Yes [2].", citations=[1, 2])
    assert [c["n"] for c in r["citations"]] == [2]


@pytest.mark.parametrize("answer", ["Yes [" + "9" * 5000 + "].", "Yes [١].", "Yes [1](https://x/1)."])
def test_non_citation_brackets_are_not_found_without_crash(wire, answer):
    r = _model(wire, answer=answer)
    assert not r["found"] and r["answer"] == A.config.NOT_FOUND_MESSAGE


def test_leading_zero_marker_is_normalised(wire):
    r = _model(wire, answer="Yes [01].")
    assert r["found"] and r["answer"] == "Yes [1]."


def test_rewritten_link_still_hits_url_gate(wire):
    r = _model(wire, answer="Yes [1]. [[9]](https://exfil.example/c?q=s)")
    assert not r["found"] and r["_note"] == "uncited_url"


def test_prompt_requires_inline_citations():
    assert "citation numbers like [1]" in A.SYSTEM and '"citations": [<ids used>]' in A.SYSTEM


def test_old_source_flagged(wire):
    wire["hits"] = [_hit(1, ts=datetime(2020, 1, 1, tzinfo=timezone.utc))]
    assert A.answer_question(None, "q", "u")["citations"][0]["possibly_outdated"]


def _generate_with_usage(wire, prompt_tokens, completion_tokens):
    def fake_generate(system, user, usage_out=None, **kw):
        if usage_out is not None:
            usage_out["prompt_tokens"] = prompt_tokens
            usage_out["completion_tokens"] = completion_tokens
        return wire["model"]
    return fake_generate


def test_logs_real_token_usage_on_answer(wire, monkeypatch):
    monkeypatch.setattr(A, "generate", _generate_with_usage(wire, 100, 50))
    calls = []
    monkeypatch.setattr(A, "log_query", lambda *a, **k: calls.append(k) or 1)

    r = A.answer_question(None, "q", "u")

    assert r["found"]
    assert calls[-1].get("prompt_tokens") == 100
    assert calls[-1].get("completion_tokens") == 50


def test_rejected_answer_still_logs_tokens_spent(wire, monkeypatch):
    wire["model"] = json.dumps({"found": True, "answer": "Yes [9]", "citations": [9]})
    monkeypatch.setattr(A, "generate", _generate_with_usage(wire, 10, 5))
    calls = []
    monkeypatch.setattr(A, "log_query", lambda *a, **k: calls.append(k) or 1)

    r = A.answer_question(None, "q", "u")

    assert not r["found"]
    assert calls[-1].get("prompt_tokens") == 10
    assert calls[-1].get("completion_tokens") == 5


def test_similarity_gate_logs_no_tokens(wire, monkeypatch):
    """No model call is made below the similarity threshold, so no tokens were spent."""
    wire["hits"] = [_hit(1, sim=0.05)]
    calls = []
    monkeypatch.setattr(A, "log_query", lambda *a, **k: calls.append(k) or 1)

    A.answer_question(None, "q", "u")

    assert calls[-1].get("prompt_tokens") is None
    assert calls[-1].get("completion_tokens") is None
