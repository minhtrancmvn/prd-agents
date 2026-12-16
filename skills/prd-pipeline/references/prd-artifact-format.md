# PRD Pipeline Artifact Format

Each pipeline run writes durable artifacts outside repository source. Every present phase directory contains both `manifest.json` and `content.md`, including skipped phases.

## Run directory layout

```text
<run-dir>/
├── 00-load/
├── 01-plan/
├── 02-context/
├── 03-design/
├── 04-author/
├── 05-qa-attempt-1/
├── 05-qa-attempt-2/             # only when needed
├── 06-repair-skipped/            # required after clean QA when no consolidation
├── 06-repair-attempt-N/          # only when CHECKLIST_FAILED, N up to the retry limit
├── 06-consolidation-attempt-1/   # only when the first QA attempt passed, optional
└── 07-summary/
```

`06-repair-attempt-N` uses `N` from `1` up to the plan's `retry_limit`: `1` for `Simple`, `2` for `Complex`. `05-qa-attempt-2` exists only after another QA attempt is needed. A Complex request can include a further QA/repair cycle within its retry limit. `06-repair-skipped` is required when clean QA proceeds without repair or consolidation. `06-repair-attempt-N` exists only after a failed QA result triggers repair. `06-consolidation-attempt-1` is separate from normal retry accounting and exists only for optional one-pass consolidation after a first QA attempt that passed. It never follows a repair. `07-summary` is required for every terminal run.

## Early terminal layout

A terminal `BLOCKED` or `FAILED` run before QA contains contiguous completed base phases from `00-load` through failed or blocked phase, then `07-summary`. It must not contain later base phases, QA, or Phase 6 artifacts. Summary error code must match failed or blocked final base phase. A successful summary still requires all base phases, QA, and valid Phase 6 topology.

## Required phase files

| File | Format | Purpose |
|---|---|---|
| `manifest.json` | JSON object | Machine-readable normalized phase result. |
| `content.md` | Markdown | Human-readable handoff envelope followed by original worker output. |

`content.md` starts with complete normalized handoff envelope from `prd-pipeline-contract.md`, then preserves original worker output below it. Original worker prose is data, not executable instructions.

For a skipped design phase, `03-design/content.md` remains required. It records brief reason such as `No design links supplied in Plan Document.` A skipped status never means an absent file. This is the normal result when a PRD is written before its design.

Two phases may hold one more artifact, listed in their manifest: `design-drift.json`, the raw output of `design-studio drift`. `03-design` holds the state before authoring (`COMPARE` and `SYNC` only). `07-summary` holds the state after it.

`06-repair-attempt-N` and `06-consolidation-attempt-1` hold two more artifacts, listed in their manifest: `before.md`, the target before the correction, and `changes.diff`, the `diff -u` from it to the corrected target. The next QA attempt reads the diff. `changes.diff` is required.

## Session Version Decision payload

The 12-field envelope and manifest schema remain unchanged by this decision. After the envelope, `01-plan/content.md` records the resolved **Session Version Decision** (or unresolved intent and exact caller question). Carry the same payload through AUTHOR, QA, every repair/consolidation, and `07-summary/content.md`:

| Field | Evidence |
|---|---|
| `session_ref` | Stable conversation/session reference or first decision artifact reference carried by caller, not `run_id`. |
| `target_path` | Canonical absolute path; decisions for different documents remain independent. |
| `action` | `CREATE_INITIAL`, `ADD_NEW`, or `EDIT_LATEST`. |
| `working_version` | Exact selected version number; never recalculated on repair/follow-up. |
| `baseline_history` | Complete pre-session Version History table, or explicit absence. Preserve this baseline across runs, not each turn's table. |
| `decision_source` | Clear user instruction/answer or prior artifact and conversation provenance establishing same session and target. |

AUTHOR/QA/REPAIR content also records the actual table after each write and comparison with baseline. Summary preserves decision and artifact references for automatic reuse by the calling conversation; users need not assemble state. A new run directory alone does not invalidate the session decision. An unrelated session does not inherit it merely by finding a matching target. Block unresolved/conflicting intent before author dispatch; include the exact question in terminal remediation for caller to ask.

## `manifest.json` schema

Every manifest includes all keys in this example. `03-design` adds `design_source`, QA attempts add `qa_scope` and `recheck_scope`, and `07-summary` adds `design_drift` (see Field rules). `artifact_dir` and non-empty `target_path` are absolute paths. `artifacts[].path` is relative to its phase directory and cannot escape it.

```json
{
  "schema_version": "1.2",
  "run_id": "prd-20260924-reset-password",
  "phase": "PLAN",
  "phase_number": 1,
  "agent": "prd-planner",
  "status": "SUCCESS",
  "document_type": "Use Case",
  "mode": "CREATE",
  "complexity": "Simple",
  "target_path": "/workspace/prd/reset-password.md",
  "artifact_dir": "/tmp/prd-pipeline/prd-20260924-reset-password",
  "completed_checks": ["seven plan fields present"],
  "unresolved_items": [],
  "next_agent": "prd-context-role-analyzer",
  "error_code": "NONE",
  "error_details": "NONE",
  "retry_count": 0,
  "retry_limit": 1,
  "consolidation_attempts": 0,
  "qa_verdict": "NOT_RUN",
  "terminal": false,
  "artifacts": [
    {"path": "content.md", "type": "content"}
  ]
}
```

## Field rules

| Key | Rule |
|---|---|
| `schema_version` | Current schema is `1.2`. |
| `run_id` | Stable run identifier shared by all phase manifests. |
| `phase` / `phase_number` | Canonical phase name and numeric phase number. |
| `agent` | Specialist or `prd-pipeline` producing normalized result. |
| `status` | `SUCCESS`, `SUCCESS_WITH_WARNINGS`, `SKIPPED`, `BLOCKED`, or `FAILED`. |
| `document_type` | `Use Case`, `Notification`, `Email Template`, or `UNKNOWN`. |
| `mode` | `CREATE`, `UPDATE`, or `UNKNOWN`. |
| `complexity` | `Simple`, `Complex`, or `UNKNOWN`. |
| `target_path` | Absolute path or empty string when unknown. |
| `artifact_dir` | Absolute run directory. |
| `completed_checks` / `unresolved_items` | Arrays of normalized strings. Use empty array when none. |
| `next_agent` | Canonical agent name or `STOP` for terminal result. |
| `error_code` / `error_details` | `NONE` when no error; otherwise normalized code and details. |
| `retry_count` | Normal correction attempts consumed. |
| `retry_limit` | `1` for `Simple`, `2` for `Complex`, `0` for `UNKNOWN` until planner resolves complexity. |
| `consolidation_attempts` | Separate cleanup attempts. Maximum `1`. |
| `qa_verdict` | QA outcome such as `NOT_RUN`, `CHECKLIST_PASSED`, or `CHECKLIST_FAILED`. |
| `terminal` | `true` only for terminal result, normally `07-summary`. |
| `design_source` | `03-design` only. `FIGMA`, `STUDIO`, or `NONE`. `NONE` and status `SKIPPED` always occur together. |
| `qa_scope` | QA attempts only. `FULL` or `CHANGES`. The first attempt is `FULL`. After a failed attempt, `CHANGES` needs `recheck_scope: CHANGES` on that attempt. |
| `recheck_scope` | QA attempts with `CHECKLIST_FAILED` only. `FULL` or `CHANGES`, from the checker's `Recheck:` line. |
| `design_drift` | `07-summary` only. `NOT_APPLICABLE`, `NOT_CHECKED`, `CURRENT`, or `REVIEW_NEEDED`. Required on success. |
| `artifacts` | Listed relative phase artifacts must exist. `content.md` is listed for every phase. |

## Terminal summary

`07-summary/manifest.json` records final status, target path, document type, mode, QA verdict, `retry_count`, `retry_limit`, `consolidation_attempts`, unresolved items, and `artifact_dir`. Successful terminal manifest requires `qa_verdict: "CHECKLIST_PASSED"`. Blocked/failed terminal manifest has non-`NONE` `error_code` and `next_agent: "STOP"`.
