"""T-012: access-map default-deny guard."""
from collections import Counter
from kb import permissions, ingest


def test_groups_for_unknown_container_returns_empty():
    assert permissions.groups_for("confluence", "NOPE-NOT-MAPPED") == []


def test_run_connector_skips_unmapped_container_without_touching_conn_or_docs():
    def boom():
        raise AssertionError("docs must not be iterated for an unmapped container")
        yield  # pragma: no cover

    stats = ingest.run_connector(None, "confluence", "NOPE-NOT-MAPPED", boom())
    assert stats == Counter()
