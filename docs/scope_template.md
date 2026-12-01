# POC scope

> Draft pre-filled from CLAUDE.md, docs/PLAN.md and the current codebase so only the
> human decisions below are left blank. Fields marked **NEEDS DECISION** are the only
> ones blocking T-001 sign-off.

- Owner / sponsor: **NEEDS DECISION**
- Data owner(s) who approved:  **NEEDS DECISION**   date:  **NEEDS DECISION**
- Problem statement (one sentence): Permission-aware RAG assistant over internal Confluence/Jira
  (then SharePoint/Drive) that answers questions by citing sources, or says "not found" —
  never surfacing restricted content to a user who lacks access.
- Pilot users (group, count): **NEEDS DECISION** (PLAN.md suggests delivery team + pre-sales, 5-10 people for Pilot A / T-090)
- Sources in scope (wave 1): Confluence spaces **NEEDS DECISION** (non-client only — e.g. handbook,
  onboarding, HIPAA/process per PLAN.md Day 1), Jira projects **NEEDS DECISION** (non-client / approved only).
  `config/access_map.yaml` currently only contains synthetic placeholders (ENG/ONB/HIPAA, ALPHA/BETA)
  used by tests — these are not approved real sources and must not be treated as scope.
- Sources in wave 2: SharePoint/Drive folder **NEEDS DECISION** (Stage 2, T-018)
- Explicitly out of scope: Slack/Teams chats, DMs, private channels, client-NDA projects not approved
- Interfaces: web app (POC); Slack/Teams bot deferred to Stage 3 (T-100) pending admin approval
- Success metrics and targets: hit@5 >= __% , correctness >= __%, citation accuracy >= __%,
  correct not-found >= __%, access tests 100% (non-negotiable, already enforced by `tests/test_security.py`),
  pilot thumbs-up >= __%, repeat users >= __  **NEEDS DECISION** (targets only; the metrics themselves are produced by `make eval`)
- Data handling: stays in our AWS account (prod) / local Docker Postgres (POC, current state);
  logs retained **NEEDS DECISION** days (`make purge`, see T-006 and `docs/data_handling_decision.md`);
  who reads logs: **NEEDS DECISION**
- Risks and mitigations: stale docs (show dates — implemented, `possibly_outdated` flag), sparse docs
  (gap report, T-065), adoption (bot in Slack, T-100)
- Open decision: when the best answer is restricted, stay silent (default) or reveal that a similar
  solution exists? — **Resolved**: stay silent. CLAUDE.md rule 5 already mandates an identical
  not-found message whether content is missing or restricted; this is enforced in code
  (`kb/answer.py`), not an open choice for this doc.
