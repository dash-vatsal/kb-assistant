def log_query(conn, user_id, question, hits, answer, found, latency_ms,
             prompt_tokens=None, completion_tokens=None) -> int:
    row = conn.execute("""
        INSERT INTO query_log (user_id, question, returned_chunk_ids, returned_doc_ids, answer, found,
                               latency_ms, prompt_tokens, completion_tokens)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (user_id, question, [h["chunk_id"] for h in hits], sorted({h["doc_id"] for h in hits}),
         answer, found, latency_ms, prompt_tokens, completion_tokens)).fetchone()
    return row[0]


def log_feedback(conn, query_id: int, rating: int, comment: str | None = None):
    conn.execute("INSERT INTO feedback (query_id, rating, comment) VALUES (%s,%s,%s)",
                 (query_id, rating, comment))


def purge_logs(conn, days: int) -> int:
    """Delete query_log rows (and their feedback) older than `days`. Returns rows deleted."""
    conn.execute("""DELETE FROM feedback WHERE query_id IN
                    (SELECT id FROM query_log WHERE ts < now() - make_interval(days => %s))""", (days,))
    return conn.execute("DELETE FROM query_log WHERE ts < now() - make_interval(days => %s)",
                        (days,)).rowcount
