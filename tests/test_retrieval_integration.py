"""T-030: 10 real queries against the synthetic corpus return the expected page.
Needs Postgres + the embedding model (`make up`, `make seed`)."""
import pytest
from kb import config
from kb.db import connect
from kb.permissions import user_groups
from kb.retrieval import hybrid_search

pytestmark = pytest.mark.integration

QUERIES = [
    ("admin_ada", "What is the code review process?", "synthetic:handbook-cr"),
    ("new_nina", "How do I report a HIPAA PHI exposure?", "synthetic:hipaa"),
    ("new_nina", "What do I get on my first week as a new employee?", "synthetic:onboarding"),
    ("alice_a", "How long do I have to submit an expense claim?", "synthetic:expenses"),
    ("bob_b", "How do I connect to the VPN?", "synthetic:vpn"),
    ("sales_sam", "Which days is the office closed for public holidays?", "synthetic:holidays"),
    ("new_nina", "When do releases go out?", "synthetic:release"),
    ("alice_a", "How did we handle HL7 integration on Project Alpha?", "synthetic:alpha-hl7"),
    ("bob_b", "How did Project Beta build the FHIR export?", "synthetic:beta-fhir"),
    ("sales_sam", "What is our standard blended rate?", "synthetic:sales-pricing"),
]


@pytest.fixture(scope="module")
def conn():
    c = connect()
    yield c
    c.close()


@pytest.mark.parametrize("user,question,expected_doc_id", QUERIES, ids=[q[1][:40] for q in QUERIES])
def test_good_hits(conn, user, question, expected_doc_id):
    groups = user_groups(conn, user)
    hits = hybrid_search(conn, question, groups)
    top = [h["doc_id"] for h in hits[: config.TOP_K_FINAL]]
    assert expected_doc_id in top, f"expected {expected_doc_id} in top hits, got {top}"
