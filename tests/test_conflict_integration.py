"""T-042: conflicting old/new code-review docs: the newer page wins and stale sources are flagged."""
import pytest
from kb.answer import answer_question
from kb.db import connect

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def conn():
    c = connect()
    yield c
    c.close()


def test_reviewer_count_question_prefers_newer_page(conn):
    res = answer_question(conn, "How many approving reviewers does a pull request need before merge?", "admin_ada")
    assert res["found"]
    assert "two" in res["answer"].lower()
    titles = [c["title"] for c in res["citations"]]
    assert "Engineering Handbook: Code Review" in titles
    old_cited = [c for c in res["citations"] if c["title"] == "Old Code Review Guide (2022)"]
    if old_cited:
        assert old_cited[0]["possibly_outdated"]
