"""T-063: token usage capture for cost tracking."""
from kb import bedrock


class _FakeClient:
    def __init__(self, usage):
        self._usage = usage

    def converse(self, **kwargs):
        resp = {"output": {"message": {"content": [{"text": "hello"}]}}}
        if self._usage is not None:
            resp["usage"] = self._usage
        return resp


def test_generate_populates_usage_out(monkeypatch):
    monkeypatch.setattr(bedrock, "client", lambda: _FakeClient({"inputTokens": 12, "outputTokens": 34}))
    usage = {}
    assert bedrock.generate("s", "u", usage_out=usage) == "hello"
    assert usage == {"prompt_tokens": 12, "completion_tokens": 34}


def test_generate_usage_out_untouched_when_missing(monkeypatch):
    monkeypatch.setattr(bedrock, "client", lambda: _FakeClient(None))
    usage = {}
    bedrock.generate("s", "u", usage_out=usage)
    assert usage == {}


def test_generate_without_usage_out_unaffected(monkeypatch):
    monkeypatch.setattr(bedrock, "client", lambda: _FakeClient({"inputTokens": 1, "outputTokens": 1}))
    assert bedrock.generate("s", "u") == "hello"
