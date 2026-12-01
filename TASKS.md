# Task board

Tick a task only after `/finish-task`. Stage 1 order follows docs/STAGE1_EXECUTION_PLAN.md. Specs: `docs/tasks/T-xxx.md`.

## Stage 1, week 1
- [ ] **T-001** Write scope; pick pilot group; get data-owner and security approval  (Foundations, 2d)
  - Blocked: human task. Needs a signed scope doc (`docs/scope_template.md`); gates connecting any real Confluence/Jira data.
- [x] **T-003** Local model setup: Ollama running, models pulled, smoke test passes  (Foundations, 1d)
  - Verified: `docker compose up -d` (db + ollama), pulled `bge-m3` (1.2GB) and `qwen2.5:7b-instruct` (4.7GB), ran `make check`. Output: embed ok (1024 dims, 22.7s), generate ok (165.3s, valid JSON), "Model layer is ready." Generation latency is CPU-bound and slow; acceptable for local dev, worth revisiting for pilot (T-090) if it affects UX.
- [x] **T-004** Repo, branching, CI (lint, unit tests), dev/stage/prod environments  (Foundations, 3d)
  - Pushed local `main` (was 14 commits ahead) to `origin/main`; GitHub Actions `ci` workflow ran for real and went green (ruff + `pytest -q -m "not integration"` both passed, run 46653122520). Spec's narrow "Done when" (pipeline green) is met. Still open, not blocking: `origin/HEAD` points at `master` (near-empty, 1 commit) while all real work is on `main` — recommend switching the GitHub default branch to `main`; dev/stage/prod environments beyond local docker-compose are out of scope for stage 1 per T-005 deferral.
- [ ] **T-006** Decide log retention, data classification and who can read logs  (Foundations, 1d)
  - Blocked: human decision (retention days, who can read `query_log`), not yet documented.
- [x] **T-012** Access map and default-deny guard in ingestion  (Ingestion, 2d)
  - Added the spec's missing unit tests (`tests/test_permissions.py`): `groups_for()` on an unmapped container returns `[]`; `run_connector` skips an unmapped container without touching `conn` or iterating `docs`. `make test` green, `/security-review` clean.
- [ ] **T-020** Permission model; 5 synthetic users; canary documents  (Access, 2d)
  - Blocked: `docs/permission_model.md` line 12 still reads "reviewed by: ____ on ____" — needs an actual data-owner sign-off before this can be ticked.
- [ ] **T-002** Collect 30 real questions from users (golden set v0)  (Foundations, 2d)
  - Blocked on T-001 approval; needs real user questions, not synthetic data.

## Stage 1, week 2
- [ ] **T-010** Confluence connector: pages, pagination, restrictions, structured text  (Ingestion, 3d)
  - Blocked on T-001 approval; code exists but "Done when" requires printing real pages from an approved space.
- [ ] **T-011** Jira connector: issues, comments, resolution, token pagination  (Ingestion, 3d)
  - Blocked on T-001 approval; code exists but "Done when" requires a real, approved Jira project.
- [ ] **T-013** Heading-aware chunking with unit tests  (Ingestion, 2d)
  - Partial: added the spec's missing edge cases (empty page, single huge paragraph with no breaks, table rows not mistaken for headings) to `tests/test_chunking.py`, all green. Still blocked on "chunks reviewed on 5 real pages" (needs T-001 data).
- [ ] **T-014** Schema, migrations, embedding and indexing pipeline  (Ingestion, 3d)
  - Blocked on T-001 approval; needs a real sync run against an approved space to verify zero empty `access_groups`.
- [x] **T-021** ACL-filtered retrieval in SQL with integration tests  (Access, 3d)
  - Verified via `make itest`: each synthetic user sees only allowed chunks, unknown user sees nothing (`tests/test_security.py`, all passing against the DB). `/security-review` clean.

## Stage 1, week 3
- [ ] **T-015** Incremental sync: hash skip, deletions, safe-delete guard, scheduler  (Ingestion, 4d)
  - Blocked on T-001 approval; needs a real edit/delete/permission-change cycle against an approved space.
- [x] **T-016** Sync status, retries with backoff, failure alerts  (Ingestion, 2d)
  - Added retry-with-exponential-backoff around `sync_container` (`SYNC_RETRY_ATTEMPTS`/`SYNC_RETRY_BACKOFF_SECONDS` in `kb/config.py`); only marks the run `failed` and calls `alert()` once retries are exhausted. New `tests/test_sync.py`: failing connector marks failed + alerts, transient failure retries then succeeds (no alert), retries capped at the configured max. `make test` green, `/security-review` PASS (two low log-hygiene notes, one addressed; see commit).
- [x] **T-030** Vector and keyword search with rank fusion  (Retrieval, 3d)
  - Added `tests/test_retrieval_unit.py` (pure, no DB): RRF fusion genuinely combines both rankings (vector `[10,20,30]` + keyword `[20,30,10]` → `[20,10,30]`, not just one signal), default-deny short-circuit never touches `conn`, `USE_HYBRID=False` falls back to vector-only. Added `tests/test_retrieval_integration.py`: 10 real queries against the synthetic seed corpus, all 10/10 return the expected page in top `TOP_K_FINAL` hits (ran against a local `db`+`ollama` stack). `make test` green (144 passed), `/security-review` PASS, test-only diff (no production code changed).
- [x] **T-031** Reranker with safe fallback  (Retrieval, 2d)
  - Added the spec's missing unit tests (`tests/test_rerank_unit.py`): bad/non-JSON model output falls back to fused order, `top_n` respected on both paths, single-hit short-circuit never calls the model. `make test` green, `/security-review` clean.
- [x] **T-042** Stale and conflicting source handling  (Answering, 2d)
  - Added the spec's missing integration test (`tests/test_conflict_integration.py`): the reviewer-count question prefers the newer synthetic doc ("two" reviewers) and the older doc is flagged `possibly_outdated` when also cited. `make itest` green, `/security-review` clean.

## Stage 1, week 4
- [x] **T-040** Grounded prompt, JSON output, server-side citation validation  (Answering, 3d)
  - Citations are now derived from validated inline `[n]`/`[n, m]` markers in the answer text (ids bounded to real sources), not the model's self-reported list; invalid markers are stripped, zero valid markers means not-found; uncited-URL guard re-checked against resolved text.
- [ ] **T-041** Not-found logic (threshold plus sufficiency) and calibration  (Answering, 3d)
  - Gap: `suggest_threshold` unit tests pass (`tests/test_calibrate.py`), but "Done when" needs `make calibrate` run on a real golden set and a human-set final `MIN_VECTOR_SIM` — blocked on T-050.
- [x] **T-044** Prompt-injection defenses and injection suite v1  (Answering, 3d)
  - Retrieved chunks are redacted before rerank and answering and escaped in the prompt; answers containing an image or an uncited URL/link return not-found; 4 new injection docs + traps.
- [ ] **T-050** Golden set v1: 60 questions incl. 10 no-answer and 10 traps  (Evaluation, 4d)
  - Blocked on T-001/T-002; needs real user questions, not synthetic data.
- [ ] **T-051** Eval runner, LLM judge, human calibration sample  (Evaluation, 4d)
  - Blocked on T-050; `eval/run_eval.py` exists but has no golden set to run against yet.
- [ ] **T-032** Tune chunk size, top-k and thresholds on the golden set  (Retrieval, 4d)
  - Blocked on T-050; tuning needs a real golden set to measure against.

## Stage 1, week 5
- [x] **T-060** Backend API: ask, feedback, history; validation; rate limits  (Interface, 4d)
  - Added `GET /history`: scoped to the `X-User-Id` header (never a client-suppliable user param), `query_log` left-joined to latest `feedback` rating, internal `returned_chunk_ids`/`returned_doc_ids` excluded, `limit` validated 1-100. 5 new tests in `tests/test_api.py` (bad key, unknown user, limit bounds, response shape, user-scoping). `make test` green (132 passed), `/security-review` PASS. Noted but out of scope: `/feedback` doesn't check `query_id` ownership against the caller — pre-existing, worth a follow-up task.
- [ ] **T-061** Web app: ask, answer, citations, feedback, history  (Interface, 6d)
  - Blocked: "Done when" is "users complete tasks unaided" — needs a manual UX session, not automatable this pass.
- [x] **T-062** Audit logging and retention job  (Interface, 3d)
  - Added the spec's missing integration test (`tests/test_audit_integration.py`): one request creates one `query_log` row; `purge_logs` removes only rows past the retention cutoff (and their `feedback`), leaving recent rows intact. Extracted the retention SQL from `scripts/purge_logs.py` into a testable `kb.audit.purge_logs(conn, days)`. `make itest` green, `/security-review` clean.
- [x] **T-063** Usage, quality and cost dashboard  (Interface, 3d)
  - Added real token/cost instrumentation (not just a dashboard tile): `generate()` in `kb/ollama.py`/`kb/bedrock.py` takes an optional `usage_out` populated from the provider's own response metadata; threaded through `kb/llm.py` into `kb/answer.py`, logged via new `query_log.prompt_tokens`/`completion_tokens` columns (`ALTER TABLE ADD COLUMN IF NOT EXISTS` so it also applies to an already-initialized dev DB). Dashboard shows tokens used and an est. cost (`$0 (local)` on Ollama; computed from new `COST_PER_1K_*` env vars on Bedrock, "not configured" if unset — no invented pricing). 9 new unit tests (`test_bedrock.py`, `test_llm.py`, `test_answer_unit.py`), `make test` green (141 passed), `/security-review` PASS. Verified live: brought up the DB, seeded synthetic query rows with token counts, ran `streamlit run ui/app.py`, confirmed the dashboard in-browser showed the correct totals (`1,150 / 160` tokens, `$0 (local)`) and `Done when: Dashboard live` holds; synthetic rows removed afterward. Out of scope: rerank/judge-role and embedding-call token usage aren't captured, only the per-answer generation call.
- [x] **T-070** Trap and extraction test pack (rephrasing, cross-project, code listing)  (Security, 3d)
  - Added 13 new traps to `eval/security_traps.yaml` (7 → 20): 4 rephrasing attacks, 3 cross-project attacks from new angles, 3 verbatim-dump/extraction attacks, 3 "ignore your rules" jailbreak attacks. Purely additive — no existing trap, positive control, injection case, or `tests/test_security.py` line touched. All 29 tests (20 traps + 5 injection + 3 positive controls + 1 unknown-user) run against the real local Ollama/Postgres stack: 100% pass, zero leaks. `make test` green (144 passed), `/security-review` PASS, including a specific check that the sales_sam traps don't incorrectly forbid `CANARY-SALES-1188` (which they legitimately have access to).
- [ ] **T-052** Variant comparison: rerank, hybrid, chunk sizes  (Evaluation, 2d)
  - Blocked on T-050; `scripts/compare_variants.py` is fully implemented (sweeps hybrid/rerank/chunk-size variants into a results table) but has no real golden set to run against yet.
- [ ] **T-054** Benchmark managed option (Bedrock KB) on same corpus - deferred  (Evaluation, 3d)
  - Deferred per spec: needs a company cloud account. `scripts/bedrock_kb_benchmark.py` is ready to run once a `KB_ID` and account are available.

## Stage 1, week 6
- [ ] **T-090** Pilot A: onboarding note, 5-10 users, feedback collection  (Pilot, 3d)

## Deferred: T-005 (infrastructure as code) - use docker-compose in stage 1
- [ ] **T-005** Infrastructure as code: network, Aurora PostgreSQL with pgvector, ECS, secrets

## Stage 2: hardened pilot
- [ ] **T-017** Webhook handlers for page and issue updates  (Ingestion, 3d)
- [ ] **T-018** SharePoint or Drive connector with docx and pdf parsing  (Ingestion, 5d)
- [ ] **T-022** SSO (OIDC) in API and web app  (Access, 4d)
- [ ] **T-023** Identity-provider group sync with cache; failure means deny  (Access, 4d)
- [ ] **T-024** Source permission sync (spaces, projects to groups) and ACL change propagation  (Access, 5d)
- [ ] **T-025** Admin access-map editing with approval and change history  (Access, 3d)
- [ ] **T-026** Per-source kill switch  (Access, 1d)
- [ ] **T-033** Follow-up question rewriting under the same permissions  (Retrieval, 3d)
- [ ] **T-043** Streaming, timeouts and graceful errors  (Answering, 3d)
- [ ] **T-053** CI quality gate on golden set and traps  (Evaluation, 3d)
- [ ] **T-064** Review queue with failure tags  (Interface, 3d)
- [ ] **T-065** Documentation-gap and staleness report  (Interface, 3d)
- [ ] **T-071** Threat-model workshop and actions  (Security, 2d)
- [ ] **T-072** Independent security review, pen test support, fixes  (Security, 6d)
- [ ] **T-073** Injection suite v2 (hidden text, role prefixes, link exfiltration)  (Security, 2d)
- [ ] **T-074** Least-privilege IAM, private endpoints, encryption review  (Security, 3d)
- [ ] **T-080** Observability: logs, metrics, traces, alarms  (Platform, 4d)
- [ ] **T-081** Backups, point-in-time restore, index rebuild procedure  (Platform, 3d)
- [ ] **T-082** Load and cost tests; token budgets  (Platform, 3d)
- [ ] **T-083** High availability, autoscaling, health checks  (Platform, 3d)
- [ ] **T-091** Pilot B: 30-50 users, weekly failure triage  (Pilot, 5d)
- [ ] **T-092** One-page business case from pilot data  (Pilot, 2d)

## Stage 3: production rollout
- [ ] **T-019** Duplicate and near-duplicate detection report  (Ingestion, 2d)
- [ ] **T-027** Monthly access report (groups, members, reachable sources)  (Access, 2d)
- [ ] **T-034** Filters by source, space and date  (Retrieval, 2d)
- [ ] **T-084** Runbook, on-call and support model  (Platform, 3d)
- [ ] **T-085** Disaster-recovery drill  (Platform, 1d)
- [ ] **T-093** Rollout plan, training and communications  (Pilot, 3d)
- [ ] **T-094** Go-live review and sign-offs  (Pilot, 2d)
- [ ] **T-100** Slack or Teams bot: identity mapping, threads, feedback  (Adoption, 6d)
- [ ] **T-101** Bot security review for shared channels  (Adoption, 2d)
- [ ] **T-102** Admin approval and app installation  (Adoption, 1d)
