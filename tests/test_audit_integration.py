"""T-062: every request is logged; purge removes old rows (and their feedback) only."""
import pytest
from kb.audit import log_query, log_feedback, purge_logs
from kb.db import connect

pytestmark = pytest.mark.integration


@pytest.fixture
def conn():
    c = connect()
    yield c
    c.close()


def test_log_query_creates_one_row(conn):
    qid = log_query(conn, "test_audit_user", "a synthetic test question", [], "answer", True, 10)
    rows = conn.execute("SELECT count(*) FROM query_log WHERE id=%s", (qid,)).fetchone()
    assert rows[0] == 1


def test_purge_removes_old_rows_and_their_feedback_only(conn):
    new_id = log_query(conn, "test_audit_user", "recent question", [], "answer", True, 10)
    old_id = conn.execute("""INSERT INTO query_log (ts, user_id, question, found, latency_ms)
                             VALUES (now() - interval '200 days', 'test_audit_user', 'old question', true, 10)
                             RETURNING id""").fetchone()[0]
    log_feedback(conn, new_id, 1)
    log_feedback(conn, old_id, -1)

    deleted = purge_logs(conn, 90)

    assert deleted >= 1
    assert conn.execute("SELECT 1 FROM query_log WHERE id=%s", (new_id,)).fetchone()
    assert not conn.execute("SELECT 1 FROM query_log WHERE id=%s", (old_id,)).fetchone()
    assert conn.execute("SELECT 1 FROM feedback WHERE query_id=%s", (new_id,)).fetchone()
    assert not conn.execute("SELECT 1 FROM feedback WHERE query_id=%s", (old_id,)).fetchone()
