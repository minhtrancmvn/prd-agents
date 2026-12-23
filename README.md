# PRD Agents

PRD Agents provides six specialists, one canonical pipeline skill, and shared authoring standards for creating and updating use-case product requirements documents (PRDs), notification requirements, and email-template requirements. `prd-pipeline` is sole executable entry point for full end-to-end runs.

The pipeline uses [DocNexus](https://www.npmjs.com/package/@kaishj91/docnexus-mcp), a knowledge graph of the workspace's PRDs, to find related requirements and check new text against them. Without an index it falls back to text search.

Repository tracks source definitions, the installer, and validation tooling only. Generated requirements, run artifacts, Claude Code settings, credentials, histories, caches, hooks, and databases are runtime state and remain outside version control.

## Supported documents

`prd-author` writes all three. The document type decides the sections.

| Document type | Main output |
|---|---|
| Use Case | User workflow, access, core functionality, grouped business rules, and optional flows or designs |
| Notification | Trigger, recipients, delivery channel, exact notification content, and dynamic variables |
| Email Template | Trigger, recipients, delivery behavior, exact email content, and dynamic variables |

## Workflow

```text
/prd-pipeline
    |
    v
LOAD -> PLAN -> CONTEXT -> DESIGN -> AUTHOR -> QA -> REPAIR/RECHECK -> REPORT
           |          |        |                  |
           |          |        +--> SKIPPED when no planned design links
           |          +--> blocks on unreadable roles or unapproved role risks
           +--> selects document type, target path, and retry budget
```

`prd-pipeline` persists phase artifacts, dispatches specialists, applies gates, and validates completed runs. It invokes these workers in pipeline-controlled order: `prd-planner`, `prd-context-role-analyzer`, at most one design reader (`prd-figma-reader` or `prd-studio-reader`), `prd-author`, and `prd-consistency-checker`. Run a named specialist only for one prepared stage with required inputs already available. Full runs use `/prd-pipeline`.

## Repository contents

| Path | Resource | Responsibility |
|---|---|---|
| `skills/prd-pipeline/SKILL.md` | `prd-pipeline` | Canonical executable full-run coordinator |
| `skills/prd-pipeline/references/prd-pipeline-contract.md` | Pipeline contract | Defines inputs, handoffs, retry rules, and terminal responses |
| `skills/prd-pipeline/references/prd-artifact-format.md` | Artifact format | Defines phase artifact pairs and manifest schema |
| `skills/prd-pipeline/references/prd-shared-authoring-standards.md` | Shared standards | Defines workspace discovery, headings, metadata, versioning, references, Out of Scope and Open Questions sections, business-rule forms, design evidence and links, dynamic variables, diagrams, language, and author handoff |
| `skills/prd-pipeline/scripts/validate-prd-pipeline.py` | Validator | Validates installed package structure and completed run artifacts |
| `skills/prd-pipeline/tests/test_validate_prd_pipeline.py` | Contract tests | Tests package, run, specialist, and README contracts |
| `install.py` | Installer | Installs, updates, and checks the installed copy |
| `tests/test_install.py` | Installer tests | Test the installer, and that it covers every agent and skill file |
| `.claude/CLAUDE.md` | Project instructions | Rules for Claude Code when it changes this repository |
| `agents/prd-planner.md` | `prd-planner` | Produces seven-field Plan Document |
| `agents/prd-context-role-analyzer.md` | `prd-context-role-analyzer` | Resolves exact role names, and finds related PRD context with DocNexus |
| `agents/prd-figma-reader.md` | `prd-figma-reader` | Reads functional Figma details through read-only tools |
| `agents/prd-studio-reader.md` | `prd-studio-reader` | Reads functional design studio details (frames, flows, concepts) through read-only tools |
| `agents/prd-author.md` | `prd-author` | Writes or updates use-case PRDs, notification requirements, and email-template requirements |
| `agents/prd-consistency-checker.md` | `prd-consistency-checker` | Reports exclusive QA verdicts and normalized findings |

Subagent files use Markdown with YAML frontmatter. Each definition declares explicit tool allowlist.

## Prerequisites

- [Claude Code](https://code.claude.com/docs/en/overview) with custom skills and subagent support.
- Python 3.10 or newer to run the pipeline validator and its tests (standard library only).
- Target workspace containing exactly one discoverable `roles-permissions.md`, or explicit roles-file path in request.
- Product context sufficient to identify scope, roles, source documents, and target requirements path.
- Optional: configured `figma-console-mcp` MCP server and Figma access when request contains Figma URLs. The server name must match the `mcp__figma-console-mcp__` tool allowlist prefix in `agents/prd-figma-reader.md`. See [Connect Claude Code to tools via MCP](https://code.claude.com/docs/en/mcp).
  - figma-console-mcp v2 loads tools in toolsets and lists only core tools by default. The reader's primary tools (`figma_get_file_data`, `figma_get_component`, `figma_get_component_for_development`, `figma_get_styles`, `figma_get_design_system_kit`) are in the `inspect` toolset. Set `FIGMA_TOOLSETS` to `inspect` (or a list that includes it, or `all`) in the server's `env`, then restart the client. The reader tries `figma_enable_toolsets` once when the tools are missing. If they are still missing, it fails with `DESIGN_READ_FAILURE` and reason `inspect toolset unavailable`.
  - After upgrading to v2, re-import the Figma Desktop Bridge plugin. v2 changed the plugin's `code.js`. `figma_capture_screenshot` needs the plugin, and `figma_get_variables` uses it when connected.
- Optional: [design studio](https://www.npmjs.com/package/@kaishj91/ai-first-design-studio) when the workspace designs in code. The workspace needs `design/` and the `design-studio` MCP server (`design-studio setup-mcp`). `design-studio drift` needs a version that has the command; with an older one the pipeline reports `NOT_CHECKED` and continues.
- Recommended: [DocNexus](https://www.npmjs.com/package/@kaishj91/docnexus-mcp) (`@kaishj91/docnexus-mcp`) as the `docnexus` MCP server, with a built index of the workspace. The server name must match the `mcp__docnexus__` tool allowlist prefix in the agents. Without it the pipeline finds related PRDs by text search.

No package manager, application runtime, or build system is required.

## Installation

`install.py` installs and updates the agents and the skill. It needs Python only.

```bash
git clone https://github.com/minhtrancmvn/prd-agents.git
cd prd-agents
python3 install.py
```

| Command | What it does |
|---|---|
| `python3 install.py` | Installs into `~/.claude`, for all projects |
| `python3 install.py --project /path/to/your/project` | Installs into that project's `.claude`, for that project only |
| `python3 install.py --check` | Shows what differs and changes nothing. Exit code 1 when something differs. Works with `--project` |
| `python3 install.py --force` | Also replaces files that were edited in the installed copy |

To update, run `git pull`, then the same install command again. Files the repository no longer has are removed from the installed copy.

**This repository is the source, and the installed copy is output.** Edit files here, then install. The installer records what it wrote in `skills/prd-pipeline/.installed`. If an installed file was edited since, the installer lists it and stops before it changes anything. Bring the edit into this repository, or use `--force` to drop it. A copy made by hand with an earlier version has no record, so its first update can need `--force` too.

The installer writes only `agents/prd-*.md` files from this repository and `skills/prd-pipeline/`. Everything else in `.claude` stays as it is: Claude Code sessions (`projects/`, `sessions/`, `history.jsonl`), memory, settings, `CLAUDE.md`, and other agents and skills.

Do not clone this repository into `~/.claude` itself. Git can then overwrite or delete your own files there.

Agents find shared standards in this order: the absolute path the pipeline passes, then `<workspace root>/.claude/skills/prd-pipeline/references/prd-shared-authoring-standards.md`, then `~/.claude/skills/prd-pipeline/references/prd-shared-authoring-standards.md`. A project-level installation therefore takes precedence over a user-level one. Earlier versions installed the file at `~/.claude/prd-shared-authoring-standards.md`; that copy is no longer read and can be deleted.

Claude Code normally detects additions or edits in existing skill and agent directories within seconds. Restart Claude Code if installation created first such directory in active session.

## Quick start

Start Claude Code from target workspace, then invoke canonical pipeline.

```text
/prd-pipeline Create a use-case PRD for resetting a password as a Generic User.
```

For update or design-backed work, pass target path, relevant source context, and design links in same `/prd-pipeline` request. Pipeline derives safe decisions from supplied context. It runs with `context: fork` and cannot prompt mid-run, so when it cannot derive a decision safely it stops with `BLOCKED` and returns the exact unresolved list. For unresolved roles, re-invoke `/prd-pipeline` with explicit approval for that exact list in the request.

### Invocation examples

Create notification requirements:

```text
/prd-pipeline Create notification requirements for notifying a Contractor when a job is assigned.

Workspace root: /absolute/path/to/project
Target path: /absolute/path/to/project/business-requirements/job-assigned-notification.md
```

Create email-template requirements:

```text
/prd-pipeline Create email-template requirements for password-reset confirmation.

Workspace root: /absolute/path/to/project
Target path: /absolute/path/to/project/business-requirements/password-reset-email.md
```

Update an existing document:

```text
/prd-pipeline Update this notification requirement with the new delivery rule.

Workspace root: /absolute/path/to/project
Target path: /absolute/path/to/project/business-requirements/job-assigned-notification.md
Preserve content outside the requested scope.
```

Use Figma-backed requirements by including explicit Figma URLs or node links:

```text
/prd-pipeline Create a use-case PRD from this design:
https://www.figma.com/design/<file-key>/<name>?node-id=<node-id>

Workspace root: /absolute/path/to/project
Target path: /absolute/path/to/project/business-requirements/example.md
```

Write a PRD from a design studio concept made first:

```text
/prd-pipeline Create a use-case PRD for contractor job management from this concept:
https://<site>/concept/<id>

Workspace root: /absolute/path/to/project
```

Add design links to a PRD that was written before its design. Requirements stay as they are, and differences become Open Questions:

```text
/prd-pipeline Update this PRD: add the links to its design.
https://<site>/s/<file>/<page>/<section>

Workspace root: /absolute/path/to/project
Target path: /absolute/path/to/project/docs/prd/example.md
```

Bring a PRD in line with changes made in the design studio:

```text
/prd-pipeline Sync this PRD from these frames:
https://<site>/f/<file>/<frame>

Workspace root: /absolute/path/to/project
Target path: /absolute/path/to/project/docs/prd/example.md
```

Optional explicit inputs reduce blocked runs:

```text
Roles path: /absolute/path/to/project/roles-permissions.md
PRD root: /absolute/path/to/project/business-requirements
Mode: CREATE
```

Use `/prd-pipeline` for complete runs. Invoke a named specialist only when required inputs for that single stage already exist.

## Run artifacts

Pipeline reports absolute run artifact location in terminal response under `Artifacts:`. Pipeline stores artifacts outside repository source and does not source-control them. Never add generated PRDs, credentials, runtime state, or run artifacts to Git.

Every phase directory has both `manifest.json` and `content.md`, including skipped phases. `manifest.json` stores normalized machine-readable state. `content.md` begins with normalized handoff envelope then preserves worker output or local evidence. Every terminal run has `07-summary`. Runs reaching QA include `05-qa-attempt-N`; only a run whose final QA verdict is `CHECKLIST_PASSED` needs a Phase 6 artifact — `06-repair-skipped`, `06-consolidation-attempt-1`, or the `06-repair-attempt-N` pairs already recorded for the run. Early terminal runs from LOAD, PLAN, CONTEXT, DESIGN, or AUTHOR stop with `07-summary` and do not create Phase 6 artifact. A blocking QA terminal stopped before a passing verdict also carries no Phase 6 artifact.

Successful terminal response has `PRD_PIPELINE_COMPLETE`, absolute target path, document type, mode, completed stages, `CHECKLIST_PASSED`, retry accounting, artifact directory, design source, design drift, follow-ups, and notes. Blocked or failed terminal response has `PRD_PIPELINE_BLOCKED` or `PRD_PIPELINE_FAILED`, phase, error, target, remediation, artifacts, and unresolved items. The pipeline runs in a fork, so this message reaches you unchanged. It is plain markdown, not a code block: fields as a bulleted list, follow-ups as a numbered list, and notes and unresolved items one per bullet.

## Status, retry, ClickUp, and design behavior

### Status and error signals

| Signal | Meaning | Next action |
|---|---|---|
| `INPUT_INVALID` | Required request, workspace, target, or checker input is missing, malformed, or unsafe | Supply valid required input and rerun from a new pipeline invocation |
| `WORKSPACE_NOT_FOUND` | Supplied workspace root does not exist | Supply existing absolute workspace root and rerun |
| `ROLES_FILE_NOT_FOUND` | Roles source missing or unreadable | Add or specify readable `roles-permissions.md`, then rerun pipeline |
| `ROLES_FILE_AMBIGUOUS` | Two or more `roles-permissions.md` files match and no roles path was supplied | Answer the returned question, then re-invoke with `Roles path: <path>` |
| `PRD_ROOT_AMBIGUOUS` | Two or more `business-requirements/` or `prd/` candidates exist and no PRD root or absolute target was supplied | Answer the returned question, then re-invoke with `PRD root: <path>` |
| `RISK_ITEMS_FOUND` | Requested roles do not resolve without approval | Correct roles or explicitly approve exact unresolved-role list |
| `PLAN_INCOMPLETE` | Planner result lacks required fields or safe target resolution, or the request has both Figma and design studio links | Supply missing scope, roles, documents, target, outline, or complexity facts; or choose one design source |
| `DESIGN_READ_FAILURE` | Required design source failed, was inaccessible, or returned malformed output or no output at all (an empty response, not a sparse-but-valid analysis) | Figma: verify MCP availability, the `inspect` toolset, and Figma access. Design studio: run `design-studio setup-mcp` in the workspace, restart Claude Code, and check the link. Then rerun |
| `AUTHOR_INPUT_INVALID` | The author received invalid type, target, mode, or required handoff input | Correct planned input or target policy and rerun |
| `AUTHOR_WRITE_FAILURE` | Author did not produce planned exact target | Correct target inputs or workspace write access, then rerun |
| `DOCUMENT_NOT_FOUND` | Planned target cannot be read before QA or is absent after authoring | Restore or create exact planned target, then rerun |
| `CHECKLIST_FAILED` | QA found blocking findings with retry budget remaining | Pipeline supplies complete findings to the author and reruns QA |
| `QA_RETRY_EXHAUSTED` | Normal correction budget consumed without clean QA | Resolve reported findings, then start new run |
| `CONSOLIDATION_REGRESSION` | Optional post-pass consolidation caused QA failure | Revert or correct consolidation changes, then start new run |
| `VALIDATION_FAILED` | Package or run-artifact validation failed, or worker/checker output was unsupported, mixed, empty, malformed, or an agent error | Repair reported artifact or contract issue; correct worker/checker input or availability; then start a new run or rerun validation as applicable |
| `CHECKLIST_PASSED` | QA found no blocking checklist issue | Pipeline validates run and reports completion |

`CHECKLIST_PASSED` and `CHECKLIST_FAILED` are mutually exclusive QA outcomes. QA-stage VALIDATION_FAILED: QA manifest status FAILED, error_code VALIDATION_FAILED, terminal false, next_agent STOP; 07-summary status FAILED, error_code VALIDATION_FAILED, terminal true, next_agent STOP. Pipeline is terminal through 07-summary, not QA manifest. REPORT-stage VALIDATION_FAILED shape remains unchanged. Pipeline does not claim success until final checker verdict passes and run validator succeeds.

### Retry budgets

Retry budget counts successful author correction attempts after a failed checklist. Initial QA does not consume a retry.

| Complexity | Correction retries | Maximum QA runs | Behavior |
|---|---:|---:|---|
| `UNKNOWN` | 0 | 0 | Planner must resolve complexity before author repair can start. |
| `Simple` | 1 | 2 | Initial QA plus at most one corrected-document recheck. |
| `Complex` | 2 | 3 | Initial QA plus at most two corrected-document rechecks. |

`retry_count` increments only after all three conditions pass:

1. The author returns non-empty correction output.
2. Exact planned target remains present and readable.
3. Pipeline persists complete `06-repair-attempt-N` artifact pair.

These events do not consume normal retry budget:

- initial checker run or later checker execution;
- failed or empty author dispatch;
- malformed, unsupported, or empty checker output;
- design analysis or design access failure;
- input, workspace, role, target, or artifact validation failures;
- optional consolidation pass after a first QA attempt with `CHECKLIST_PASSED`.

### Recheck scope

A correction fixes every finding and applies the checker's recommendations in one pass. The checker then says how much to check again:

| What the checker found | Recheck | What it covers |
|---|---|---|
| Wording or format only, such as passive voice or rule numbering | `CHANGES` | The changed lines |
| Anything about requirements, such as a contradiction, a missing rule, or a wrong role | `FULL` | The whole document |

Both scopes read the diff of the correction. They check that every finding is fixed, that nothing else changed, and that no requirement was lost. The first QA attempt is always `FULL`.

Simple timeline:

```text
QA1 CHECKLIST_FAILED
  -> repair1 succeeds; retry_count becomes 1
  -> QA2 CHECKLIST_PASSED: complete
     or
  -> QA2 CHECKLIST_FAILED: QA_RETRY_EXHAUSTED
```

Complex timeline:

```text
QA1 CHECKLIST_FAILED
  -> repair1 succeeds; retry_count becomes 1
  -> QA2 CHECKLIST_FAILED
  -> repair2 succeeds; retry_count becomes 2
  -> QA3 CHECKLIST_PASSED: complete
     or
  -> QA3 CHECKLIST_FAILED: QA_RETRY_EXHAUSTED
```

When the first QA attempt is `CHECKLIST_PASSED` with recommendations, pipeline may perform one separate consolidation attempt. Consolidation never follows a repair, does not change `retry_count`, and cannot create another consolidation attempt. Pipeline reruns QA once after consolidation, with scope `CHANGES`:

- pass -> record `consolidation=passed`;
- fail -> stop with `CONSOLIDATION_REGRESSION`; do not spend normal retry budget to repair that regression.

`QA_RETRY_EXHAUSTED` means all allowed successful correction attempts were consumed and final QA still failed. Start a new pipeline run after resolving remaining findings.

### ClickUp verification

Without supplied external evidence or authorized lookup, live ClickUp state is `NOT_CHECKED`. Pipeline may perform URL syntax checks but never treats syntax as live verification and never invents ClickUp URLs or validity claims.

### Design behavior

A run reads one design source: Figma, the design studio, or none. It never reads both. The order of work is free:

| Order of work | Design phase | What the design may change |
|---|---|---|
| PRD first, design later | `SKIPPED` | Nothing. `## Flows` and `## Designs` are left out until links exist. |
| Figma design or studio concept first, PRD from it | `SOURCE` | Elements, labels, states, and flow come from the design. |
| Update with design studio links | `COMPARE` | Nothing. Each difference becomes an Open Question. |
| Sync from the design studio, on request | `SYNC` | Differences are applied, except where the screen spec is older than the PRD. Those become Open Questions. |

Screen specs are written from the PRD, so a PRD update leaves them behind. After a successful update the pipeline runs `design-studio drift` and reports the specs to review (`design_drift`). It never edits `design/`.

Pipeline calls a design reader only for explicit design links in Plan Document. No planned links creates `03-design` artifact pair with `SKIPPED` status and non-empty reason; skipped does not mean artifacts are absent. Required design source failure ends run with `DESIGN_READ_FAILURE`. An empty response means no output at all; sparse but valid analysis is evidence and does not become failure solely for being sparse.

## Workspace conventions

### Roles and permissions

Role-consuming phases resolve roles source in this order: explicit request or Plan Document path, then workspace `**/roles-permissions.md` search. No match is terminal `ROLES_FILE_NOT_FOUND`; two or more matches are terminal `ROLES_FILE_AMBIGUOUS` with the candidate list and a question for the user. Role names in requirements must match canonical source exactly. User Access wraps role names in backticks; body text uses “user” or “users” instead of repeating names, except rules that apply to only some of the document's roles.

### PRD root

Target and search paths resolve in this order: explicit PRD root, then a single `business-requirements/` or `prd/` directory at any depth, then workspace root following existing folder conventions. A candidate nested inside another candidate does not count separately. Two or more candidates are terminal `PRD_ROOT_AMBIGUOUS` with the candidate list and a question for the user. `UPDATE` retains supplied existing target after normalization; pipeline never substitutes a different path.

### Metadata, references, and updates

Every generated document starts with `clickup-page` YAML metadata. Agents leave it empty when no ClickUp page exists; when set, it holds a single absolute `https://` URL. Cross-document references are `[Document Title](clickup-page URL)` links, or the exact filename in backticks when the source has no `clickup-page`. Every document has a `Version`, `Date`, and `Changes` table with the newest version as the bottom row; minor bumps go 1.9 → 1.10.

Keep one working version per document per thread/session. A clear new-version request adds one row once; an edit-latest request edits the selected row. Follow-ups, resume, QA repairs, and consolidation reuse that version even across new pipeline run IDs. Preserve pre-session history. If initial intent for an existing document is unclear, ask before authoring: “For <target_path>, add a new version or edit the latest version?” Pipeline returns this question to the calling conversation when running in a fork; the caller asks it and resumes with the answer. Session Version Decision and baseline history travel in phase content artifacts, not new manifest fields.

### Document conventions

Headings are an H1 title, unnumbered H2 sections, and H3 subsections (H4 only inside Core Functionality). Every document type has an optional `Out of Scope` section after Overview and an optional `Open Questions` section that records facts the source material does not supply, so authors never guess. Business Rules are the acceptance criteria: a plain sentence for a fixed limit, Given/When/Then for behaviour triggered by an action or event. Notification and email documents share one `Dynamic Variables` table format. Position and layout are allowed; spacing, alignment, colours, fonts, and styling are not. Authors end with an `AUTHOR_COMPLETE` handoff block, or `AUTHOR_NEEDS_INPUT` with a question when they cannot write.

### Functional design boundary

`prd-figma-reader` is read-only. It records functional labels, element types, states, statuses, behavior, validation hints, visibility, placement (region, container, grouping), navigation, literal content, source URL, node ID, screens analysed, and unresolved ambiguities. It does not report appearance or call Figma write, comment, annotation, FigJam edit, or Slides edit tools. It never calls `figma_call`, which v2 marks destructive because it runs other tools by name. `prd-studio-reader` is read-only too: it reads specs, flows, and concepts, and never calls the studio's `update_spec`, `set_spec_source`, or `check`. Agent-authored diagrams use ASCII in plain `text` code blocks unless user asks for Mermaid.

## Development and validation

Keep agent names unique, preserve YAML frontmatter, and keep `prd-pipeline` contract aligned with specialist prompts. Read-only agents must not gain write tools without concrete need. When a test guards a read-only agent's `tools:` allowlist, pin the exact set so any added tool fails the suite. Author agents need `Write` and `Edit` for target requirement files.

Run commands from repository root.

```bash
python3 -m unittest discover -s skills/prd-pipeline/tests -p 'test_*.py' -v
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 skills/prd-pipeline/scripts/validate-prd-pipeline.py package --skill-root skills/prd-pipeline
python3 skills/prd-pipeline/scripts/validate-prd-pipeline.py run --run-dir /absolute/path/to/run --repository-root /absolute/path/to/workspace
python3 -m py_compile skills/prd-pipeline/scripts/validate-prd-pipeline.py skills/prd-pipeline/tests/test_validate_prd_pipeline.py install.py
git diff --check
python3 install.py
```

`install.py` finds `agents/prd-*.md` and everything in `skills/prd-pipeline/` by itself. When a change adds another kind of component (a second skill, a hook, a command), or moves one, update `SOURCES` in `install.py` in the same change. `tests/test_install.py` fails while a file under `agents/` or `skills/` is not covered.

The run validator receives `--repository-root` so it can reject accidental run artifacts inside target repository. Use an artifact directory outside that root.

Run inventory check after definition changes.

```bash
python3 - <<'PY'
from pathlib import Path
import re

expected = {
    "prd-planner",
    "prd-context-role-analyzer",
    "prd-figma-reader",
    "prd-studio-reader",
    "prd-author",
    "prd-consistency-checker",
}

files = sorted(Path("agents").glob("prd-*.md"))
assert len(files) == 6, f"expected 6 PRD agents, found {len(files)}"
names = set()
for path in files:
    match = re.search(r"^name:\s*([^\s]+)\s*$", path.read_text(), re.MULTILINE)
    assert match, f"missing name in {path}"
    names.add(match.group(1))
assert names == expected, f"agent mismatch: {sorted(names ^ expected)}"
for path in (
    Path("skills/prd-pipeline/SKILL.md"),
    Path("skills/prd-pipeline/references/prd-pipeline-contract.md"),
    Path("skills/prd-pipeline/references/prd-artifact-format.md"),
    Path("skills/prd-pipeline/references/prd-shared-authoring-standards.md"),
    Path("skills/prd-pipeline/scripts/validate-prd-pipeline.py"),
    Path("skills/prd-pipeline/tests/test_validate_prd_pipeline.py"),
):
    assert path.is_file(), f"missing pipeline file: {path}"
skill = Path("skills/prd-pipeline/SKILL.md").read_text()
for name in expected:
    assert name in skill, f"pipeline skill does not reference {name}"
print("validated 6 PRD agents, pipeline package, shared standards, and skill references")
PY
```

## Privacy and repository scope

Root `.gitignore` denies all files by default and includes only tracked agent sources, `skills/prd-pipeline/` (including shared standards), the installer and its tests, `.claude/CLAUDE.md`, and README. Keep local Claude Code settings, tokens, MCP credentials, histories, caches, sessions, generated requirements, and run artifacts out of version control.
