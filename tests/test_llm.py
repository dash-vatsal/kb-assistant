import pytest
from kb import config, llm, ollama


class _Resp:
    def __init__(self, data, status=200): self._d, self.status_code, self.text = data, status, "x"
    def json(self): return self._d
    def raise_for_status(self): pass


def test_embed_checks_dimension(monkeypatch):
    monkeypatch.setattr(ollama.requests, "post", lambda *a, **k: _Resp({"embeddings": [[0.1] * 768]}))
    with pytest.raises(RuntimeError, match="768"):
        ollama.embed("hi")


def test_embed_ok(monkeypatch):
    monkeypatch.setattr(ollama.requests, "post", lambda *a, **k: _Resp({"embeddings": [[0.1] * config.EMBED_DIM]}))
    assert len(ollama.embed("hi")) == config.EMBED_DIM


def test_generate_sends_context_size_and_json_mode(monkeypatch):
    seen = {}

    def fake(url, json=None, timeout=None):
        seen.update(url=url, **json)
        return _Resp({"message": {"content": "{}"}})
    monkeypatch.setattr(ollama.requests, "post", fake)
    assert ollama.generate("s", "u", json_mode=True) == "{}"
    assert seen["format"] == "json" and seen["options"]["num_ctx"] == config.OLLAMA_NUM_CTX and seen["stream"] is False


def test_connection_error_is_friendly(monkeypatch):
    def boom(*a, **k): raise ollama.requests.ConnectionError("down")
    monkeypatch.setattr(ollama.requests, "post", boom)
    with pytest.raises(RuntimeError, match="Is it running"):
        ollama.embed("hi")


def test_provider_switch(monkeypatch):
    monkeypatch.setattr(config, "LLM_PROVIDER", "nope")
    with pytest.raises(ValueError):
        llm.embed("x")


def test_generate_populates_usage_out(monkeypatch):
    monkeypatch.setattr(ollama.requests, "post", lambda *a, **k: _Resp(
        {"message": {"content": "hi"}, "prompt_eval_count": 50, "eval_count": 20}))
    usage = {}
    assert ollama.generate("s", "u", usage_out=usage) == "hi"
    assert usage == {"prompt_tokens": 50, "completion_tokens": 20}


def test_generate_usage_out_untouched_when_counts_missing(monkeypatch):
    monkeypatch.setattr(ollama.requests, "post", lambda *a, **k: _Resp({"message": {"content": "hi"}}))
    usage = {}
    ollama.generate("s", "u", usage_out=usage)
    assert usage == {}


def test_llm_generate_threads_usage_out_to_provider(monkeypatch):
    seen = {}

    def fake_generate(system, user, role="answer", max_tokens=1024, temperature=0.0,
                       json_mode=False, usage_out=None):
        seen["usage_out_passed"] = usage_out is not None
        if usage_out is not None:
            usage_out["prompt_tokens"] = 1
            usage_out["completion_tokens"] = 2
        return "ok"

    monkeypatch.setattr(ollama, "generate", fake_generate)
    usage = {}
    assert llm.generate("s", "u", usage_out=usage) == "ok"
    assert seen["usage_out_passed"] is True
    assert usage == {"prompt_tokens": 1, "completion_tokens": 2}
