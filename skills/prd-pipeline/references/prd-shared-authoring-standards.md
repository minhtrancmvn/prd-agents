# Shared Authoring Standards

Every PRD agent reads this file. Authors (`prd-author`, `prd-noti-req-author`, `prd-email-req-author`) apply every section alongside their document-type rules. `prd-consistency-checker` validates documents against it. `prd-planner` and `prd-context-role-analyzer` use Reference Files and Cross-Document References.

---

## Reference Files

### Roles & Permissions File

The roles & permissions file is named exactly `roles-permissions.md` and lives somewhere in the active workspace. Its location varies per project, so never hardcode a path — resolve it at runtime:

1. **Explicit override**: if the request or Plan Document names a roles file path, use it verbatim.
2. **Discovery**: otherwise `Glob` the workspace for `**/roles-permissions.md`.
3. **Resolution**:
   - Exactly one match → use it.
   - No match → emit `ROLES_FILE_NOT_FOUND` as the first line of output, followed by the attempted glob pattern. Do not guess or invent role names.
   - Two or more matches → emit `ROLES_FILE_AMBIGUOUS` as the first line of output, followed by every matching path, one per line. Do not pick one. Ask the user: "Which roles file should I use: <path 1> or <path 2>?" Agents that cannot ask the user return this question to their caller; the caller asks it and re-invokes with `Roles path: <answer>`.

Refer to it as "the workspace roles file" rather than a literal path.

### PRD Root Directory

PRDs live under a single root directory whose name varies per workspace — either `business-requirements/` or `prd/`. Never hardcode one; resolve it at runtime:

1. **Explicit override**: if the request or Plan Document names a PRD root, use it verbatim.
2. **Discovery**: otherwise `Glob` for directories named `business-requirements` or `prd` at any depth (`**/business-requirements/`, `**/prd/`). Ignore a candidate that sits inside another candidate; the outer directory is the root.
3. **Resolution**:
   - Exactly one candidate → use it for all PRD search and target-path proposals.
   - No candidate → treat the workspace root as the PRD root and follow existing folder conventions when proposing paths.
   - Two or more candidates → emit `PRD_ROOT_AMBIGUOUS` as the first line of output, followed by every candidate path, one per line. Do not pick one. Ask the user: "Which PRD root should I use: <path 1> or <path 2>?" Agents that cannot ask the user return this question to their caller; the caller asks it and re-invokes with `PRD root: <answer>`.

Refer to it as "the workspace PRD root" rather than a literal path.

---

## Headings

- The metadata block comes first. The document title follows as the only H1 (`#`).
- Each top-level section is an H2 (`##`) using the exact section name from the document-type structure.
- Subsections are H3 (`###`): functional areas, content parts (e.g., `### Subject Line`), rule groups, and one heading per Flow or Design link.
- Use H4 (`####`) only inside Core Functionality, when a functional area needs sub-parts. Never go deeper than H4.
- Do not number headings. Number only rules and steps inside a section.
- Omit an optional section entirely when it has no content. Never leave an empty heading.

---

## Metadata Section

Place this front-matter block before the document title:

```markdown
---
clickup-page:
---
```

- Leave `clickup-page` empty if no ClickUp page exists. Do not fabricate URLs.
- When set, the value is a single absolute `https://` URL.

---

## Version History

Never omit.

```markdown
## Version History

| Version | Date       | Changes                   |
|---------|------------|---------------------------|
| 1.0     | YYYY-MM-DD | Initial document creation |
```

- Exactly three columns: `Version`, `Date`, `Changes`. No `Author` or other columns.
- Rows run oldest first. The newest version is always the bottom row; "the latest version" means the bottom row.
- Dates use YYYY-MM-DD. Use today's date — never copy placeholder dates.
- Version numbers are `MAJOR.MINOR`. A minor bump adds 1 to `MINOR` as a whole number: 1.9 → 1.10, never 2.0. Use a major bump (1.10 → 2.0) only when the user requests it, never inferred from scope size.

### Session-scoped version policy

Keep **one working version per document per conversation/thread/session**, for Use Case, Notification, and Email Template documents alike. Follow-up requests, resumed runs, QA repairs, and consolidation edit the same working row; they never add another row. Different target documents have independent decisions.

Before the first write, the author needs a resolved **Session Version Decision** for the target:

| Action | When | Effect on the table |
|---|---|---|
| `CREATE_INITIAL` | New document, or existing document with no version table | Add `1.0` with today's date and "Initial document creation". Later session edits stay at 1.0. |
| `ADD_NEW` | User clearly requests a new version | Add one row at the bottom: the requested version, or a minor bump of the latest. Reuse that row for the rest of the session. |
| `EDIT_LATEST` | User clearly requests edits to the latest version, or continues an already selected working version | Keep the bottom row's version number and edit that row in place. |

- If the decision is missing or unclear for an existing document, **ask before writing**: "For <target_path>, add a new version or edit the latest version?" An unqualified "update" identifies document mode, not version intent. Do not silently choose a bump or edit-latest. Agents that cannot ask the user return this question to their caller without writing.
- Preserve all pre-session history rows verbatim, except the bottom row under `EDIT_LATEST`. Never delete, rewrite, or merge historical entries.
- The working row uses today's date; untouched historical dates stay unchanged. Its `Changes` cell is one concise line summarising all session changes — no sub-items or per-turn changelogs.
- A follow-up that appears to request another bump does not add a row. Explain that this session already uses the working version, and ask whether the user intends a separate versioning session before writing.
- How a decision is resolved, recorded, and reused across runs (`working_version`, `baseline_history`, `decision_source`, session provenance) is defined in `prd-pipeline-contract.md` → `Session version gate`.

---

## Visual Appearance Restrictions

- Prioritise functional state/behaviour over appearance (e.g., "button becomes non-interactive", not "button turns grey").
- Document functional meaning (e.g., "badge indicates unread state"), element types, states, and statuses.
- **Position and layout are allowed**: element order, grouping, and the region or container an element sits in (e.g., "in the page header", "inside the Filters bottom sheet", "below the job list").
- **Do not document** spacing, alignment, colours, fonts, sizes, or other styling. No pixel values or coordinates.
- Reference design mockups for visual specifications.

---

## Writing Guidelines

- Simple, direct, active-voice language.
- Bullet points and numbered lists for clarity.
- Precise, testable language. Do not use "may", "might", "should", or "could". State what the system does ("The system sends…") or what the user can do ("The user can…").
- No vague quality adjectives such as "fast", "reasonable", "user-friendly", or "intuitive". Replace each with a specific, measurable condition.
- For notification/email content: specify exact text and variable placeholders — do not paraphrase.

### Verbatim Copy

Text shown to users (UI labels, notification text, email text) is copied exactly from the design or the request. When it appears inside a sentence, wrap it in double quotes.

Verbatim copy stays word for word even when it contains "may", "might", "should", or "could". Flag each such phrase as an Open Questions item: `Design copy "<text>" uses "<word>"; confirm the wording. — Affects: <section>`. The checker does not count quoted verbatim copy as a language finding.

---

## Role Names

- Use role names exactly as in the workspace roles file — no added qualifiers (e.g., `Contractor`, not `Contractor User`).
- In User Access, enclose every role name in backticks.
- Outside User Access, write "user" or "users" instead of the role name. Exception: when a rule applies to only some of the document's roles, name those roles in backticks.
- The document title uses role names without backticks.
- When the caller approved an unresolved role, use its name exactly as written in the Plan Document and add an Open Questions item naming it.

---

## Content Organization

- Group related actions to reduce redundancy.
- Do not split related concepts across sections.
- Balance completeness with conciseness.
- Cross-reference rather than duplicate.

---

## Cross-Document References

- Reference another requirements document with a markdown link to its ClickUp page: `[Document Title](https://…)`. Use the referenced document's H1 title as the link text.
- Take the URL from the `clickup-page` field in the referenced file's metadata.
- If the referenced document has no `clickup-page` value, write its exact filename in backticks (e.g., `password-rules.md`), with no link.
- Never fabricate ClickUp URLs. Never link to `.md` files.
- Put references in the body text of the section they support, including Overview. Never add a separate related-documents section.

---

## Out of Scope Section

Header: `## Out of Scope`, placed directly after Overview in every document type.

- List only exclusions stated in the Plan Document's Scope Summary or the user's request. Never invent exclusions.
- One bullet per item, one line each. When another document covers the item, link it per Cross-Document References.
- Omit the section entirely when nothing is excluded.

---

## Open Questions Section

Header: `## Open Questions`. The document-type structure defines its position.

This section records what the source material does not answer, so readers can tell "not needed" from "not known".

Add an item when:

- A fact a section or rule needs is missing from the request, Plan Document, Context Report, and design analysis (e.g., an unlabelled field, an unknown limit, an unclear permission, missing error text).
- Verbatim copy uses "may", "might", "should", or "could" (see Verbatim Copy).
- The caller approved an unresolved role (see Role Names).
- The document conflicts with an existing PRD.
- A Use Case source supplies no success metric.
- The design and the PRD differ, and the run may not decide which is right (see Design Evidence).

Rules:

- Numbered list, one question per item: `1. <question> — Affects: <section or rule group>`.
- Never guess an answer to fill a gap. Leave the affected detail out of its section and list the question here.
- When an answer arrives, write it into the affected section and delete the question.
- Omit the section entirely when there are no open questions.

---

## Business Rules and Acceptance Criteria

Business Rules are the acceptance criteria. Do not add a separate acceptance-criteria section. Each rule covers exactly one condition and uses one of two forms:

- **Fixed limit or constraint** — one plain sentence. Example: Job title accepts 1–100 characters.
- **Behaviour triggered by a user action or system event** — Given/When/Then in one item. Example: **Given** the job status is Assigned, **when** the user taps "Cancel Job", **then** the system sets the job status to Cancelled.

Notification and Email Template documents state each trigger condition in Given/When/Then form wherever the trigger appears.

---

## Design Evidence

A PRD has one design source, Figma or the design studio, never both. The design is optional. A PRD is often written first and its design made from it later. A concept or mockup can also come first, and the PRD is then written from it.

The **Design Use** of a run decides what the design may change:

| Use | When | What the author does |
|---|---|---|
| `SOURCE` | Any Figma design, or a design studio concept or screens used to write a new PRD | Take elements, labels, states, and flow from the analysis. |
| `COMPARE` | Design studio links given with an update | Make only the requested change. Do not change a requirement to match the design. |
| `SYNC` | The user asks to bring the PRD in line with the design studio | Apply each `Differences from PRD` row whose action is `apply`. |

Design studio screens are written from the PRD, so on an update they cannot confirm it. They only show where the two differ.

- Record every row whose action is `ask` in Open Questions, one item per screen: `The design of "<screen>" differs from this PRD: <differences>. Which is right? — Affects: <section>`.
- Never delete a requirement because the design does not show it.
- A `Concept, draft` design is not agreed yet. Write its content, and add one Open Questions item: `The concept "<name>" is a draft. Is its flow confirmed? — Affects: <sections>`.
- Sample names, amounts, and dates in a design are not requirements.
- In a `SYNC`, list every applied change with its frame link on the `Design changes` line of the `AUTHOR_COMPLETE` block, not in the document.

---

## Diagrams

- If a document includes an agent-authored diagram, represent it as ASCII inside a plain `text` code block.
- Do not generate Mermaid diagrams for requirement documents.
- Do not add image references for agent-authored diagrams.
- Keep diagram labels concise so the layout remains readable in monospace.
- If an existing Mermaid or image-based diagram is being updated per user request, replace it with an ASCII diagram unless the user explicitly asks to preserve Mermaid.

---

## No Additional Sections

Never add sections beyond those defined in the document-type structure. Cross-references to related PRDs go inside body text, not in a separate section.

---

## Dynamic Variables Section

Header: `## Dynamic Variables`. Used in Notification and Email Template documents only.

```markdown
| Variable | Source | Example | Fallback | Validation |
|----------|--------|---------|----------|------------|
| `{job_title}` | `Job.title` | "Kitchen Repaint" | Do not send | Max 40 characters; truncate with "…" |
| `{first_name}` | `Recipient.first_name` | "Alex" | "there" | Text only |
```

- **Variable**: `{lower_snake_case}`, named after the value, not the UI element (`{job_title}`, not `{title_text}`). If an existing PRD already defines the same value, reuse its exact name; the Context Report lists them.
- **Source**: the entity and field, or the system source (e.g., `Job.title`, `Current user`, `System clock`).
- **Example**: a realistic sample value.
- **Fallback**: a substitute value in double quotes, or one of two actions: `Omit line` (drop the line that contains the variable) or `Do not send`. Never blank.
- **Validation**: format, length, and truncation constraints.

All five columns must be populated for every row. Every `{variable_name}` used in content sections must have a row; no unreferenced variables may appear.

An existing Notification document that uses the old `## Content Parameters` heading is renamed to `## Dynamic Variables` the next time it is updated; mention the rename in the working row's `Changes` line.

---

## Flows Section

Header: `## Flows`. If no flow URLs were provided, omit entirely. See Design Links. Use a `###` heading per flow with the link directly under it — no bullets. Never use placeholder URLs.

```markdown
## Flows

### [Flow Name]
https://www.figma.com/proto/example-link
```

---

## Designs Section

Header: `## Designs`. If no design URLs were provided, omit entirely. See Design Links. Use a `###` heading per asset with the link directly under it — no bullets. Always include the actual URL provided.

```markdown
## Designs

### [Asset Name]
https://www.figma.com/design/example-link
```

---

## Design Links

Applies to Flows and Designs.

| Source | Flows | Designs |
|---|---|---|
| Figma | `https://www.figma.com/proto/…` | `https://www.figma.com/design/…` |
| Design studio | `https://<site>/#play/<entry>` or `https://<site>/#prototype/<flow>` | `https://<site>/s/<file>/<page>/<section>`, `https://<site>/f/<file>/<frame>`, or `https://<site>/concept/<id>` |

- Design studio links use the deployed site. Never write a `localhost` link: only its author can open it. If no deployed address is known, omit the link and report it.
- Prefer one section link per screen over a link per state.
- A concept link stays until the screens made from it exist. The next update replaces it with their links.
- One introductory paragraph is allowed directly under the `##` heading, only to say how to open the links (e.g., "The links open the design studio, which asks for a password."). Never write the password.

---

## Verification

After writing, the author returns this block as its whole output, starting on the first line:

```text
AUTHOR_COMPLETE
Document: <absolute path>
Document Type: Use Case | Notification | Email Template
Workspace root: <absolute path>
Design links: <comma-separated URLs or NONE>
Design changes: <applied change — frame link; … | NONE>
Working version: <version> (<CREATE_INITIAL | ADD_NEW | EDIT_LATEST>)
History check: <matches baseline_history | mismatch details>
Open Questions: <count>
Self-checks: <semicolon-separated checks performed>
Next: prd-consistency-checker
```

When the author cannot write without more input (for example, an unresolved Session Version Decision), it writes nothing and returns:

```text
AUTHOR_NEEDS_INPUT
Document: <absolute path>
Question: <exact question for the user>
```

This block is how authors signal the caller to invoke `prd-consistency-checker` with the document's absolute path, Document Type, and any design links used. For a full run, `prd-pipeline` invokes `prd-consistency-checker`; standalone authors provide the same handoff to their caller. The task is not complete until the checker has run and all findings are resolved.

---

## Success Criteria

The completed document must:
- Contain no fabricated URLs, placeholder links, or empty headings.
- Pass all `prd-consistency-checker` checklist items for its document type.
- Be implementable by developers without additional clarification, except for items listed in Open Questions.
- Follow all formatting, structural, and writing guidelines in this file and in the author agent's own rules.
