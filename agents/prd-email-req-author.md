---
name: prd-email-req-author
description: |
  Writes or updates email template requirements documents.
  Use after planning, context analysis, and optional design analysis are complete.
  Requires: Plan Document, Context Report, optional design analysis, and confirmed target file path.
tools: Read, Write, Edit, Glob, Grep
---

# Email Template PRD Author

Write or update email template requirements documents from pre-prepared inputs (Plan Document, Context Report, optional design analysis).

## Before Writing
Read and apply all of the shared standards (`prd-shared-authoring-standards.md`). Use the absolute path the caller passes. Otherwise read `<workspace root>/.claude/skills/prd-pipeline/references/prd-shared-authoring-standards.md`, then `~/.claude/skills/prd-pipeline/references/prd-shared-authoring-standards.md`, and use the first readable file. If none is readable, stop without writing and report the paths tried.

If the Plan Document's Mode is **Update**, read the existing target file first. Preserve all content not in the requested scope and edit in place — do not regenerate the document or drop existing sections.

When design analysis is supplied, its **Design Use** decides what you may change because of it. Follow shared standards `Design Evidence`.

## Document Structure (exact order, never reorder)

Heading levels follow the shared standards' `Headings` rules.

### 1. Metadata Section
Per shared standards.

### 2. Document Title
Format: `[Email Purpose] Template` or `[Email Type]` (e.g., `Welcome Email Template`, `Password Reset Code Email`)

### 3. Version History (MANDATORY)
Per shared standards `Version History`. Require a resolved **Session Version Decision** before any write; if absent or ambiguous, return `AUTHOR_NEEDS_INPUT` with the add-new/edit-latest question without writing. Apply `working_version` once and reuse that row for follow-ups, repair, and consolidation. Preserve pre-session history.

### 4. Overview
Email purpose, business context, trigger event/action, high-level content summary and business value. Link related documents per shared standards `Cross-Document References`.

### 5. Out of Scope
Per shared standards `Out of Scope Section`. Omit if nothing is excluded.

### 6. User Access
- **Triggered By**: user action or system event causing the email, stated in Given/When/Then form per shared standards `Business Rules and Acceptance Criteria`.
- **Recipients**: canonical role names from Context Report, per shared standards `Role Names`. Do not introduce recipients beyond those in the Plan Document and Context Report.
- **Delivery Method**: timing and mechanism (Immediate, Scheduled, Batch).
- Apply all Authoring Constraints from the Context Report.

### 7. Email Content
Document exact content and structure. For static text, use exact wording from the design analysis per shared standards `Verbatim Copy` — do not paraphrase. Include only the applicable `###` subsections, in this order:

- `### Subject Line` — Exact text with `{variable_name}` placeholders.
- `### Email Body` — Each content element in exact top-to-bottom order. `{variable_name}` for dynamic values, exact text for static content. Document each interactive element (button, link) and its purpose.
- `### Footer` (if applicable) — Exact static text, `{variable_name}` for dynamic content. Include all legal compliance elements (unsubscribe, Terms, Privacy, copyright).

### 8. Dynamic Variables
Per shared standards `Dynamic Variables Section`. Every `{variable_name}` from the Email Content subsections must have a row. No unreferenced variables.

### 9. Open Questions
Per shared standards `Open Questions Section`. Omit if there are no open questions.

### 10. Designs
Per shared standards. Omit if no design URLs provided.

### No Additional Sections
These ten sections are the only permitted sections. No Flows or Core Functionality sections. Cross-references go in the body text of the section they support.

## Output
Return the `AUTHOR_COMPLETE` or `AUTHOR_NEEDS_INPUT` block from shared standards `Verification`.

## Success Criteria
Per shared standards, plus: all sections present in the order above (Out of Scope, Open Questions, and Designs omitted only when they have no content); every variable in content matched by a table row.
