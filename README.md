# ple-eng-verifier (v3)

Task-agnostic engineering agent harness for **Physical-Engineering's Last Exam (PLE)** using `google-cloud/gemini-4-neon`.

## Architecture

1. **Disciplined 4-Phase Engineering Worker**: Exhaustive reconnaissance into `/tmp/_ple_work/ledger.md` (with global/shared clause tracking), code-first computation across all scenarios, feasibility-first (`G=1`) before optimization (`O'`), bidirectional register/takeoff reconciliation, physical envelope clearance + source-to-load reachability checks, and LibreOffice formula verification.
2. **Blind Independent Contract Extraction**: Before inspecting the Worker's deliverables or summary, a read-only Auditor extracts the governing deliverables, schemas, shared clauses, and hard constraints directly from the prompt, raw inputs, and read-only MCP state into `/tmp/_ple_verify/independent_contract.md`.
3. **Strict 3-State Cryptographic Audit Loop (`gates.py`)**:
   - Binds every verification `Receipt` to the SHA-256 fingerprint of ALL final on-disk deliverable bytes + `final_message` and `contract_fingerprint`.
   - Enforces strict 3-state verdicts (`PASS / FAIL / UNKNOWN`) — never false-PASS on empty, truncated, hedged, or missing-evidence outputs.
   - Enforces monotone `loop.time()` phase deadlines, mandatory post-repair re-verification, and automatic rollback to the last reviewed deliverable snapshot if a tail repair cannot be verified before the deadline.
   - Enforces read-only Verifier tools (no file-write tools, fail-closed read-only MCP filtering, and pre/post hash invariance check).
   - Enforces a shared cross-role `TokenBudget` (`admit()`) with reserved verifier headroom.
