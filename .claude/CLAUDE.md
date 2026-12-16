# PRD Agents

Source of the PRD agents and the `prd-pipeline` skill. `README.md` describes what they do and how a run works.

## Source and installed copy

- Edit files in this folder only. `~/.claude/agents/prd-*.md` and `~/.claude/skills/prd-pipeline/` are the installed copy: `install.py` writes them.
- After a change, run the checks below, then `python3 install.py`. Until then, Claude Code still runs the old version.
- If the installer reports files as `edited`, someone changed the installed copy. Show the user the difference and bring over what they want to keep. Use `--force` only when they agree.
- Never edit, move, or delete anything else in `~/.claude`. It holds the user's Claude Code sessions (`projects/`, `sessions/`, `history.jsonl`, `file-history/`), memory, settings, and global `CLAUDE.md`.

## Layout

| Path | What it holds |
|---|---|
| `agents/prd-*.md` | The specialist agents, one file each |
| `skills/prd-pipeline/SKILL.md` | The pipeline: phases, gates, and dispatch |
| `skills/prd-pipeline/references/` | The contract, the artifact format, and the shared authoring standards |
| `skills/prd-pipeline/scripts/` | The validator for the package and for completed runs |
| `skills/prd-pipeline/tests/` | Contract tests for the agents, skill, validator, and README |
| `install.py`, `tests/` | The installer and its tests |

## Keep these in step

A change is complete only when everything it touches agrees:

| Change | Also update |
|---|---|
| Add, rename, or remove an agent | `CANONICAL_AGENTS` in the validator, the `SKILL.md` frontmatter, the contract's specialist table, and in `README.md` the contents table, the specialist count, and the inventory check |
| Add another kind of component, or move one | `SOURCES` in `install.py`, its tests, and the README's Installation section |
| Change what the installer does or its options | `tests/test_install.py`, the README's Installation section, and this file |
| Change a phase, status, error code, or manifest field | The validator and its tests, the contract, the artifact format, `SKILL.md`, and `README.md` |
| Add or change a document type | `prd-author.md`, the checker's checklist for the type, and the planner's section outline |
| Change an authoring rule | The shared standards first, then `prd-consistency-checker.md` |
| Change an agent's `tools:` line | The test that pins the exact list. Readers, the planner, the context analyzer, and the checker stay read-only |

## Checks

```bash
python3 -m unittest discover -s skills/prd-pipeline/tests
python3 -m unittest discover -s tests
python3 skills/prd-pipeline/scripts/validate-prd-pipeline.py package --skill-root skills/prd-pipeline
git diff --check
```

## Git

- Work on a branch. Commit only when the user asks.
- `.gitignore` ignores everything that is not listed in it. Add a new top-level file there, or git will not see it.
- This file is at `.claude/CLAUDE.md`, not in the root, on purpose. An older setup has `~/.claude` as a clone of this repository, and a tracked root `CLAUDE.md` would overwrite the user's global one there.
