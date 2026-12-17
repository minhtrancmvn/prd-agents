from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType


VALIDATOR_PATH = Path(__file__).parents[1] / "scripts" / "validate-prd-pipeline.py"
CONTRACT_PATH = Path(__file__).parents[1] / "references" / "prd-pipeline-contract.md"
ARTIFACT_FORMAT_PATH = Path(__file__).parents[1] / "references" / "prd-artifact-format.md"

CONTRACT_REQUIRED_TERMS = {
    "STATUS:",
    "DOCUMENT_TYPE:",
    "MODE:",
    "TARGET_PATH:",
    "ERROR_CODE:",
    "CHECKLIST_PASSED",
    "QA_RETRY_EXHAUSTED",
    "CONSOLIDATION_REGRESSION",
}

ARTIFACT_REQUIRED_TERMS = {
    "manifest.json",
    "content.md",
    "schema_version",
    "retry_count",
    "consolidation_attempts",
    "qa_verdict",
    "07-summary",
    "Early terminal layout",
}

PACKAGE_VALIDATOR_STUB = (
    "from __future__ import annotations\n"
    "\n"
    "\n"
    "def main() -> int:\n"
    "    return 0\n"
)

SKILL_PATH = Path(__file__).parents[1] / "SKILL.md"
SKILL_REQUIRED_FRONTMATTER = {
    "name: prd-pipeline",
    "version: 1.2.0",
    "user-invocable: true",
    "  - Agent",
    "  - Task",
}
SKILL_REQUIRED_PHASES = (
    "### Phase 0: LOAD",
    "### Phase 1: PLAN",
    "### Phase 2: CONTEXT AND ROLES",
    "### Phase 3: DESIGN",
    "### Phase 4: AUTHOR",
    "### Phase 5: QA",
    "### Phase 6: REPAIR AND RECHECK",
    "### Phase 7: REPORT",
)
SKILL_REQUIRED_AGENTS = {
    "prd-planner",
    "prd-context-role-analyzer",
    "prd-figma-reader",
    "prd-studio-reader",
    "prd-author",
    "prd-consistency-checker",
}
SKILL_REQUIRED_REFERENCES = {
    "references/prd-pipeline-contract.md",
    "references/prd-artifact-format.md",
    "validate-prd-pipeline.py run --run-dir",
}

REPOSITORY_ROOT = Path(__file__).parents[3]
README_PATH = REPOSITORY_ROOT / "README.md"
README_REQUIRED_TERMS = {
    "skills/prd-pipeline/SKILL.md",
    "python3 install.py",
    "/prd-pipeline",
    "manifest.json",
    "content.md",
    "QA_RETRY_EXHAUSTED",
    "NOT_CHECKED",
    "validate-prd-pipeline.py package",
    "validate-prd-pipeline.py run",
}
README_INSTALL_COMMANDS = (
    "git clone https://github.com/minhtrancmvn/prd-agents.git",
    "python3 install.py",
    "python3 install.py --project /path/to/your/project",
    "python3 install.py --check",
    "python3 install.py --force",
)
README_VALIDATOR_COMMANDS = (
    "python3 skills/prd-pipeline/scripts/validate-prd-pipeline.py package --skill-root skills/prd-pipeline",
    "python3 skills/prd-pipeline/scripts/validate-prd-pipeline.py run --run-dir /absolute/path/to/run --repository-root /absolute/path/to/workspace",
)
README_REQUIRED_STATUS_SIGNALS = {
    "INPUT_INVALID",
    "WORKSPACE_NOT_FOUND",
    "AUTHOR_INPUT_INVALID",
    "DOCUMENT_NOT_FOUND",
    "ROLES_FILE_AMBIGUOUS",
    "PRD_ROOT_AMBIGUOUS",
}
AUTHOR_PATH = REPOSITORY_ROOT / "agents" / "prd-author.md"
FIGMA_READER_PATH = REPOSITORY_ROOT / "agents" / "prd-figma-reader.md"
STUDIO_READER_PATH = REPOSITORY_ROOT / "agents" / "prd-studio-reader.md"
PLANNER_PATH = REPOSITORY_ROOT / "agents" / "prd-planner.md"
CONTEXT_PATH = REPOSITORY_ROOT / "agents" / "prd-context-role-analyzer.md"
CHECKER_PATH = REPOSITORY_ROOT / "agents" / "prd-consistency-checker.md"
SHARED_STANDARDS_PATH = Path(__file__).parents[1] / "references" / "prd-shared-authoring-standards.md"
OLD_STANDARDS_PATH = "~/.claude/prd-shared-authoring-standards.md"
STANDARDS_LOOKUP_PATHS = (
    "<workspace root>/.claude/skills/prd-pipeline/references/prd-shared-authoring-standards.md",
    "~/.claude/skills/prd-pipeline/references/prd-shared-authoring-standards.md",
)
DOCUMENT_SECTIONS = {
    "Use Case": ["Metadata", "Title", "Version History", "Overview", "Out of Scope", "User Access", "Core Functionality",
                 "Business Rules", "Open Questions", "Flows", "Designs"],
    "Notification": ["Metadata", "Title", "Version History", "Overview", "Out of Scope", "User Access",
                     "Notification Content Requirements", "Dynamic Variables", "Open Questions", "Designs"],
    "Email Template": ["Metadata", "Title", "Version History", "Overview", "Out of Scope", "User Access",
                       "Email Content", "Dynamic Variables", "Open Questions", "Designs"],
}
STANDARDS_READER_AGENTS = ("prd-author", "prd-consistency-checker", "prd-planner", "prd-context-role-analyzer")
CHECKER_FIRST_LINE_STATUSES = {
    "CHECKLIST_PASSED",
    "CHECKLIST_FAILED",
    "INPUT_INVALID",
    "DOCUMENT_NOT_FOUND",
    "ROLES_FILE_NOT_FOUND",
    "ROLES_FILE_AMBIGUOUS",
}


spec = importlib.util.spec_from_file_location("validate_prd_pipeline", VALIDATOR_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError(f"Unable to load validator from {VALIDATOR_PATH}")
validator: ModuleType = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = validator
spec.loader.exec_module(validator)


def setUpModule() -> None:
    # These tests check the repository, including README.md, which is not installed.
    if not (REPOSITORY_ROOT / "install.py").is_file():
        raise unittest.SkipTest("run these tests in the prd-agents repository, not in an installed copy")


class SessionVersionContractTests(unittest.TestCase):
    def test_readme_matches_session_version_policy(self) -> None:
        text = README_PATH.read_text(encoding="utf-8")
        for rule in (
            "one working version per document per thread/session",
            "add a new version or edit the latest version?",
            "Follow-ups, resume, QA repairs, and consolidation reuse that version",
            "Preserve pre-session history",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)
        self.assertNotIn("Updates edit existing row unless user explicitly requests", text)

    def test_shared_policy_keeps_one_working_version_per_document_per_session(self) -> None:
        text = SHARED_STANDARDS_PATH.read_text(encoding="utf-8")
        for rule in (
            "one working version per document per conversation/thread/session",
            "ADD_NEW", "EDIT_LATEST", "CREATE_INITIAL",
            "Preserve all pre-session history rows verbatim",
            "add a new version or edit the latest version?",
            "`Session version gate`",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)

    def test_contract_owns_session_decision_resolution(self) -> None:
        text = CONTRACT_PATH.read_text(encoding="utf-8")
        for rule in (
            "fresh run_id does not start a new session",
            "working_version", "baseline_history", "decision_source",
            "Only consolidate duplicate rows proven to have been produced in the current session",
            "compare the actual table to `baseline_history`",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)

    def test_version_history_rows_run_oldest_first_with_whole_number_minor(self) -> None:
        text = SHARED_STANDARDS_PATH.read_text(encoding="utf-8")
        self.assertIn("The newest version is always the bottom row", text)
        self.assertIn("1.9 → 1.10, never 2.0", text)

    def test_unclear_intent_returns_question_before_authoring(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        question = "For <target_path>, add a new version or edit the latest version?"
        self.assertIn(question, text)
        self.assertIn("caller must ask this question before re-invoking", text)
        plan = text.split("### Phase 1: PLAN", 1)[1].split("### Phase 2:", 1)[0]
        self.assertIn("PLAN_INCOMPLETE", plan)
        self.assertIn("Version intent unresolved", plan)
        self.assertIn("Do not dispatch context or author", plan)

    def test_pipeline_reuses_session_decision_across_runs_and_all_writes(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        self.assertIn("fresh run_id does not start a new session", text)
        self.assertIn("conversation history and prior run artifacts", text)
        self.assertIn("Do not require users to construct session state", text)
        for phase, next_phase in ((4, 5), (5, 6), (6, 7)):
            with self.subTest(phase=phase):
                section = text.split(f"### Phase {phase}:", 1)[1].split(f"### Phase {next_phase}:", 1)[0]
                self.assertIn("Session Version Decision", section)
        self.assertIn("baseline_history", text)

    def test_artifact_contract_persists_session_decision_without_changing_envelope(self) -> None:
        text = ARTIFACT_FORMAT_PATH.read_text(encoding="utf-8")
        for field in ("Session Version Decision", "session_ref", "target_path", "action",
                      "working_version", "baseline_history", "decision_source"):
            with self.subTest(field=field):
                self.assertIn(field, text)
        self.assertIn("12-field envelope and manifest schema remain unchanged", text)
        self.assertIn("07-summary/content.md", text)

    def test_author_requires_decision_and_reuses_it_for_repairs(self) -> None:
        text = AUTHOR_PATH.read_text(encoding="utf-8")
        for rule in ("Session Version Decision", "before any write", "working_version",
                     "repair", "consolidation", "pre-session history"):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)
        self.assertNotIn("do NOT add a new version row unless the user explicitly asks for one", text)

    def test_planner_separates_document_mode_from_version_intent(self) -> None:
        text = (REPOSITORY_ROOT / "agents" / "prd-planner.md").read_text(encoding="utf-8")
        self.assertIn("Update does not mean ADD_NEW", text)
        self.assertIn("Session Version Decision", text)
        self.assertIn("unresolved", text)

    def test_checker_compares_actual_history_to_session_baseline(self) -> None:
        text = CHECKER_PATH.read_text(encoding="utf-8")
        self.assertIn("Session Version Decision", text)
        self.assertIn("baseline_history", text)
        self.assertIn("working_version", text)
        self.assertIn("CHECKLIST_FAILED", text)
        self.assertIn("pre-session history", text)

    def test_specialist_contract_carries_decision_and_clarification_question(self) -> None:
        text = CONTRACT_PATH.read_text(encoding="utf-8")
        self.assertIn("Session Version Decision", text)
        self.assertIn("Version intent unresolved", text)
        self.assertIn("caller must ask", text)
        for agent in ("prd-author", "prd-consistency-checker"):
            row = next(line for line in text.splitlines() if line.startswith(f"| `{agent}` |"))
            with self.subTest(agent=agent):
                self.assertIn("Session Version Decision", row)


class TerminalResponseContractTests(unittest.TestCase):
    """The forked run's final message reaches the user unchanged, so it must read as markdown."""

    SECTIONS = ((SKILL_PATH, "## Final Output"), (CONTRACT_PATH, "## Terminal responses"))

    def test_terminal_responses_are_markdown_lists_not_text_blocks(self) -> None:
        for path, heading in self.SECTIONS:
            text = path.read_text(encoding="utf-8")
            section = text.split(heading, 1)[1].split("\n## ", 1)[0]
            with self.subTest(path=path.name):
                self.assertNotIn("```text\nPRD_PIPELINE", text)
                self.assertIn("reaches the user unchanged", section)
                self.assertIn("The fences below only mark the templates.", section)
                self.assertIn("`NONE` on one line", section)
                self.assertIn("\nFollow-ups:\n\n1. ", section)
                self.assertIn("\nNotes:\n\n- ", section)
                self.assertIn("\nUnresolved:\n\n- ", section)
                self.assertNotIn("semicolon-separated", section)

    def test_skill_keeps_one_failure_template(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        self.assertEqual(text.count("\nPRD_PIPELINE_BLOCKED\n"), 1)
        self.assertIn("report in the blocked or failed form under Final Output", text)


class ReadmeContractTests(unittest.TestCase):
    def test_readme_documents_canonical_pipeline_contract(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertEqual(
            {term for term in README_REQUIRED_TERMS if term not in readme_text},
            set(),
        )

    def test_readme_documents_exact_install_commands_for_both_scopes(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        for command in README_INSTALL_COMMANDS:
            with self.subTest(command=command):
                self.assertIn(command, readme_text)

    def test_readme_installs_standards_with_skill_not_separately(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertNotIn("cp prd-shared-authoring-standards.md", readme_text)
        self.assertNotIn('cp "$CLONE_ROOT"/prd-shared-authoring-standards.md', readme_text)
        self.assertIn("skills/prd-pipeline/references/prd-shared-authoring-standards.md", readme_text)

    def test_readme_documents_exact_validator_commands(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        for command in README_VALIDATOR_COMMANDS:
            with self.subTest(command=command):
                self.assertIn(command, readme_text)

    def test_readme_requires_artifacts_outside_repository(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertIn("outside repository source", readme_text)
        self.assertIn("outside that root", readme_text)

    def test_readme_documents_required_terminal_statuses(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertEqual(
            {signal for signal in README_REQUIRED_STATUS_SIGNALS if signal not in readme_text},
            set(),
        )

    def test_readme_limits_phase_six_artifacts_to_clean_qa_runs(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertIn("Every terminal run has `07-summary`.", readme_text)
        self.assertIn("only a run whose final QA verdict is `CHECKLIST_PASSED` needs a Phase 6", readme_text)
        self.assertIn("LOAD, PLAN, CONTEXT, DESIGN, or AUTHOR", readme_text)
        self.assertIn("do not create Phase 6 artifact", readme_text)
        self.assertIn("A blocking QA terminal stopped before a passing verdict also carries no Phase 6 artifact.", readme_text)

    def test_readme_documents_python_floor(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertIn("Python 3.10 or newer", readme_text)

    def test_readme_and_gitignore_do_not_track_removed_superpowers_docs(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        gitignore_text = (REPOSITORY_ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertNotIn("docs/superpowers", readme_text)
        self.assertNotIn("docs/superpowers", gitignore_text)
        self.assertNotIn("!/docs/", gitignore_text)

    def test_readme_states_what_the_installer_leaves_alone(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertNotIn("rm -rf", readme_text)
        self.assertIn("Claude Code sessions (`projects/`, `sessions/`, `history.jsonl`)", readme_text)
        self.assertIn("Do not clone this repository into `~/.claude` itself", readme_text)

    def test_project_instructions_never_sit_at_the_repository_root(self) -> None:
        # A clone in ~/.claude would let git replace the user's global CLAUDE.md.
        gitignore_lines = (REPOSITORY_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertNotIn("!/CLAUDE.md", gitignore_lines)
        self.assertIn("!/.claude/CLAUDE.md", gitignore_lines)

    def test_readme_figma_failure_wording_distinguishes_empty_from_sparse(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertIn("no output at all", readme_text)
        self.assertIn("valid analysis is evidence", readme_text)
        self.assertIn("`figma-console-mcp` MCP server", readme_text)

    def test_readme_routes_unresolved_roles_to_caller_reinvocation(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertIn("cannot prompt mid-run", readme_text)
        self.assertIn("re-invoke `/prd-pipeline` with explicit approval", readme_text)

    def test_readme_defines_validation_failed_for_artifacts_and_worker_output(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        for term in (
            "Package or run-artifact validation failed",
            "unsupported, mixed, empty, malformed, or an agent error",
        ):
            with self.subTest(term=term):
                self.assertIn(term, readme_text)

    def test_readme_removes_obsolete_manual_orchestration_guidance(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertNotIn("Until its tool allowlist includes Agent", readme_text)
        for obsolete in (
            "main Claude Code conversation",
            "main conversation",
            "manually coordinate",
        ):
            with self.subTest(obsolete=obsolete):
                self.assertNotIn(obsolete, readme_text)

    def test_readme_states_canonical_pipeline_routing_sentence(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertIn("`prd-pipeline` is sole executable entry point for full end-to-end runs.", readme_text)
        self.assertIn("Full runs use `/prd-pipeline`", readme_text)


class PackageValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

    def make_skill_root(self) -> Path:
        return Path(self.temp_dir.name) / "prd-pipeline"

    def make_complete_skill_root(self) -> Path:
        root = self.make_skill_root()
        (root / "references").mkdir(parents=True)
        (root / "scripts").mkdir()
        (root / "tests").mkdir()
        phases = "\n".join(f"### Phase {number}: {name}" for number, name in enumerate(
            ("LOAD", "PLAN", "CONTEXT AND ROLES", "DESIGN", "AUTHOR", "QA", "REPAIR AND RECHECK", "REPORT")
        ))
        (root / "SKILL.md").write_text(
            "---\n"
            "name: prd-pipeline\n"
            "description: Coordinate PRD workflows.\n"
            "version: 1.0.0\n"
            "user-invocable: true\n"
            "allowed-tools:\n"
            "  - Read\n"
            "---\n"
            f"{phases}\n",
            encoding="utf-8",
        )
        (root / "references" / "prd-pipeline-contract.md").write_text(" ".join(CONTRACT_REQUIRED_TERMS), encoding="utf-8")
        (root / "references" / "prd-artifact-format.md").write_text(" ".join(ARTIFACT_REQUIRED_TERMS), encoding="utf-8")
        (root / "references" / "prd-shared-authoring-standards.md").write_text("# Shared Authoring Standards", encoding="utf-8")
        (root / "scripts" / "validate-prd-pipeline.py").write_text(PACKAGE_VALIDATOR_STUB, encoding="utf-8")
        (root / "tests" / "test_validate_prd_pipeline.py").write_text("tests", encoding="utf-8")
        return root

    def test_package_requires_skill_references_script_and_tests(self) -> None:
        root = self.make_skill_root()
        errors = validator.validate_package(root)
        self.assertEqual(
            {error.code for error in errors},
            {
                "missing_skill",
                "missing_contract",
                "missing_artifact_format",
                "missing_shared_standards",
                "missing_validator",
                "missing_tests",
            },
        )

    def test_complete_package_passes(self) -> None:
        root = self.make_complete_skill_root()
        self.assertEqual(validator.validate_package(root), [])

    def test_package_validator_fixture_is_parseable_python(self) -> None:
        compile(PACKAGE_VALIDATOR_STUB, "validate-prd-pipeline.py", "exec")

    def test_package_rejects_contract_missing_required_term(self) -> None:
        root = self.make_complete_skill_root()
        (root / "references" / "prd-pipeline-contract.md").write_text("STATUS:", encoding="utf-8")
        self.assertIn("invalid_contract", {error.code for error in validator.validate_package(root)})

    def test_package_rejects_artifact_format_missing_required_term(self) -> None:
        root = self.make_complete_skill_root()
        (root / "references" / "prd-artifact-format.md").write_text("manifest.json", encoding="utf-8")
        self.assertIn("invalid_artifact_format", {error.code for error in validator.validate_package(root)})

    def test_contract_reference_contains_required_terms(self) -> None:
        contract_text = CONTRACT_PATH.read_text(encoding="utf-8")
        self.assertEqual(
            {term for term in CONTRACT_REQUIRED_TERMS if term not in contract_text},
            set(),
        )

    def test_artifact_format_reference_contains_required_terms(self) -> None:
        artifact_format_text = ARTIFACT_FORMAT_PATH.read_text(encoding="utf-8")
        self.assertEqual(
            {term for term in ARTIFACT_REQUIRED_TERMS if term not in artifact_format_text},
            set(),
        )

    def test_skill_structure_contains_required_frontmatter_phases_agents_and_references(self) -> None:
        self.assertTrue(SKILL_PATH.is_file(), "missing_skill")
        skill_text = SKILL_PATH.read_text(encoding="utf-8")
        self.assertEqual(
            {term for term in SKILL_REQUIRED_FRONTMATTER if term not in skill_text},
            set(),
        )
        self.assertEqual(
            [phase for phase in SKILL_REQUIRED_PHASES if phase not in skill_text],
            [],
        )
        self.assertEqual(
            {agent for agent in SKILL_REQUIRED_AGENTS if agent not in skill_text},
            set(),
        )
        self.assertEqual(
            {term for term in SKILL_REQUIRED_REFERENCES if term not in skill_text},
            set(),
        )


def declared_tools(path: Path) -> set[str]:
    line = next(line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("tools:"))
    return {tool.strip() for tool in line.removeprefix("tools:").split(",")}


class DesignSourceContractTests(unittest.TestCase):
    def test_studio_reader_tool_allowlist_is_exact(self) -> None:
        # Adding update_spec, set_spec_source, check, Write, Edit, or Bash must fail.
        self.assertEqual(
            declared_tools(STUDIO_READER_PATH),
            {"Read", "Glob", "Grep"}
            | {
                f"mcp__design-studio__{name}"
                for name in (
                    "read_design_link",
                    "get_section",
                    "list_frames",
                    "list_flows",
                    "get_frame_spec",
                    "screenshot_frame",
                )
            },
        )

    def test_docnexus_tools_stay_read_only(self) -> None:
        self.assertEqual(
            declared_tools(CONTEXT_PATH),
            {"Read", "Glob", "Grep"}
            | {f"mcp__docnexus__{name}" for name in ("prd_index_status", "prd_query", "prd_context", "prd_impact")},
        )
        self.assertEqual(
            declared_tools(CHECKER_PATH),
            {"Read", "Glob", "Grep"} | {f"mcp__docnexus__{name}" for name in ("prd_index_status", "prd_analyze")},
        )

    def test_docnexus_is_optional(self) -> None:
        self.assertIn("This never blocks the run", CONTEXT_PATH.read_text(encoding="utf-8"))
        self.assertIn("report `DocNexus: NOT_USED` as an informational note", CHECKER_PATH.read_text(encoding="utf-8"))

    def test_studio_reader_handles_links_the_mcp_server_does_not_resolve(self) -> None:
        text = STUDIO_READER_PATH.read_text(encoding="utf-8")
        for term in ("#play/", "#prototype/", "/concept/", "An overview is never an analysis", "DESIGN_READ_FAILURE"):
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_planner_allows_one_design_source(self) -> None:
        text = PLANNER_PATH.read_text(encoding="utf-8")
        self.assertIn("DESIGN_SOURCE_CONFLICT", text)
        self.assertIn("never both", text)
        question = "Which design source should this run use: Figma or the design studio?"
        for path in (PLANNER_PATH, CONTRACT_PATH):
            with self.subTest(path=path.name):
                self.assertIn(question, path.read_text(encoding="utf-8"))

    def test_prd_without_design_is_a_normal_path(self) -> None:
        self.assertIn("This is normal: a PRD is often written before its design", PLANNER_PATH.read_text(encoding="utf-8"))
        self.assertIn("This is the normal path when the PRD comes before its design", SKILL_PATH.read_text(encoding="utf-8"))
        self.assertIn("Their absence is never a finding", CHECKER_PATH.read_text(encoding="utf-8"))

    def test_design_uses_are_defined_once_and_used_everywhere(self) -> None:
        standards = SHARED_STANDARDS_PATH.read_text(encoding="utf-8")
        for use in ("SOURCE", "COMPARE", "SYNC"):
            self.assertIn(f"| `{use}` |", standards)
        self.assertIn("Follow shared standards `Design Evidence`", AUTHOR_PATH.read_text(encoding="utf-8"))

    def test_sync_cannot_undo_newer_requirements(self) -> None:
        self.assertIn("when the spec is `stale`", STUDIO_READER_PATH.read_text(encoding="utf-8"))
        self.assertIn("require action `ask` on every row whose spec is `stale`", SKILL_PATH.read_text(encoding="utf-8"))
        self.assertIn("Never delete a requirement because the design does not show it", SHARED_STANDARDS_PATH.read_text(encoding="utf-8"))

    def test_drift_is_reported_and_never_blocks(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        self.assertIn("design-studio drift --prd <absolute-target-path> --json", text)
        self.assertIn("Drift never fails or blocks a run", text)
        self.assertIn("Write to `design/`. Report stale screen specs", text)

    def test_prd_links_never_point_to_localhost(self) -> None:
        self.assertIn("Never write a `localhost` link", SHARED_STANDARDS_PATH.read_text(encoding="utf-8"))
        self.assertIn("`localhost` and other local addresses are a finding", CHECKER_PATH.read_text(encoding="utf-8"))


class SpecialistAgentContractTests(unittest.TestCase):
    def test_agent_files_are_exactly_the_canonical_agents(self) -> None:
        files = {path.stem for path in (REPOSITORY_ROOT / "agents").glob("prd-*.md")}
        self.assertEqual(files, SKILL_REQUIRED_AGENTS)
        self.assertEqual(files | {"prd-pipeline"}, validator.CANONICAL_AGENTS)

    def test_figma_reader_distinguishes_sparse_data_from_tool_failure(self) -> None:
        text = FIGMA_READER_PATH.read_text(encoding="utf-8")
        self.assertIn("valid sparse result", text)

    def test_figma_reader_reports_source_traceability(self) -> None:
        text = FIGMA_READER_PATH.read_text(encoding="utf-8")
        for field in ("Source URL", "Node ID", "Screens Analysed", "Unresolved Ambiguities"):
            with self.subTest(field=field):
                self.assertIn(field, text)

    def test_checker_accepts_workspace_root_and_external_verification(self) -> None:
        text = CHECKER_PATH.read_text(encoding="utf-8")
        self.assertIn("Workspace root", text)
        self.assertIn("External ClickUp verification evidence", text)

    def test_checker_reports_not_checked_without_live_evidence(self) -> None:
        text = CHECKER_PATH.read_text(encoding="utf-8")
        self.assertIn("NOT_CHECKED", text)

    def test_checker_declares_exclusive_first_line_statuses(self) -> None:
        text = CHECKER_PATH.read_text(encoding="utf-8")
        match = re.search(
            r"First line must be exactly one of:\n\n```text\n(?P<statuses>[^`]+)```",
            text,
        )
        self.assertIsNotNone(match, "missing checker first-line status fence")
        assert match is not None
        self.assertEqual(set(match.group("statuses").splitlines()), CHECKER_FIRST_LINE_STATUSES)
        self.assertIn(
            "Exactly one status appears as first line, with no preceding text.",
            text,
        )

    def test_shared_standards_use_pipeline_compatible_checker_handoff(self) -> None:
        text = SHARED_STANDARDS_PATH.read_text(encoding="utf-8")
        self.assertIn("signal the caller", text)
        self.assertIn("`prd-pipeline` invokes `prd-consistency-checker`", text)
        self.assertIn("standalone authors provide the same handoff to their caller", text)
        self.assertNotIn("signal the orchestrator", text)
        verification = text.split("## Verification", 1)[1]
        for line in ("AUTHOR_COMPLETE", "AUTHOR_NEEDS_INPUT", "Next: prd-consistency-checker", "History check:"):
            with self.subTest(line=line):
                self.assertIn(line, verification)

    def test_pipeline_accepts_and_maps_all_checker_statuses(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        match = re.search(
            r"Require trimmed first line to equal exactly one documented status and full non-empty body:\n\n```text\n(?P<statuses>[^`]+)```",
            text,
        )
        self.assertIsNotNone(match, "missing pipeline checker-status fence")
        assert match is not None
        self.assertEqual(set(match.group("statuses").splitlines()), CHECKER_FIRST_LINE_STATUSES)
        for status, mapping in {
            "CHECKLIST_PASSED": "QA manifest SUCCESS, qa_verdict CHECKLIST_PASSED, error_code NONE",
            "CHECKLIST_FAILED": "QA manifest SUCCESS, qa_verdict CHECKLIST_FAILED, error_code CHECKLIST_FAILED",
            "ROLES_FILE_NOT_FOUND": "terminal BLOCKED, error_code ROLES_FILE_NOT_FOUND, next_agent STOP",
            "ROLES_FILE_AMBIGUOUS": "terminal BLOCKED, error_code ROLES_FILE_AMBIGUOUS, next_agent STOP",
            "INPUT_INVALID": "terminal FAILED, error_code INPUT_INVALID, next_agent STOP",
            "DOCUMENT_NOT_FOUND": "terminal FAILED, error_code DOCUMENT_NOT_FOUND, next_agent STOP",
        }.items():
            with self.subTest(status=status):
                self.assertIn(f"{status} -> {mapping}", text)

    def test_skill_delegates_relative_target_resolution_to_shared_standards(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        self.assertIn("prd-shared-authoring-standards.md", text)
        self.assertIn("`PRD Root Directory`", text)
        for term in ("explicit PRD root", "`business-requirements/`", "`prd/`", "workspace root"):
            with self.subTest(term=term):
                self.assertIn(term, text)
        self.assertNotIn("<workspace_root>/prd", text)

    def test_skill_report_validator_command_passes_repository_root(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        commands = [line for line in text.splitlines() if "validate-prd-pipeline.py run" in line]
        self.assertTrue(commands, "missing REPORT validator command")
        for command in commands:
            with self.subTest(command=command):
                self.assertIn("--repository-root", command)

    def test_skill_places_validator_evidence_record_inside_summary(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        self.assertIn("as a file inside `07-summary`", text)
        self.assertIn("list that record as a relative artifact entry in `07-summary/manifest.json`", text)

    def test_skill_figma_failure_wording_distinguishes_empty_from_sparse(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        self.assertIn("no output at all", text)
        self.assertIn("valid analysis is evidence", text)

    def test_skill_terminates_for_role_approval_instead_of_prompting(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        self.assertIn("context: fork", text)
        self.assertIn("do not prompt the user mid-run", text)
        self.assertIn("instruct the caller to re-invoke with explicit approval", text)
        self.assertNotIn("ask user only whether to approve", text)

    def test_qa_validation_failed_artifact_shape_matches_across_contract_surfaces(self) -> None:
        expected = (
            "QA-stage VALIDATION_FAILED: QA manifest status FAILED, error_code VALIDATION_FAILED, "
            "terminal false, next_agent STOP; 07-summary status FAILED, error_code VALIDATION_FAILED, "
            "terminal true, next_agent STOP. Pipeline is terminal through 07-summary, not QA manifest. "
            "REPORT-stage VALIDATION_FAILED shape remains unchanged."
        )
        for label, path in (
            ("SKILL", SKILL_PATH),
            ("contract", CONTRACT_PATH),
            ("README", README_PATH),
        ):
            with self.subTest(document=label):
                self.assertIn(expected, path.read_text(encoding="utf-8"))

    def test_skill_contract_and_readme_share_one_phase_six_rule(self) -> None:
        skill_text = SKILL_PATH.read_text(encoding="utf-8")
        contract_text = CONTRACT_PATH.read_text(encoding="utf-8")
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertIn("When the final QA verdict is `CHECKLIST_PASSED`, a Phase 6 artifact exists", skill_text)
        self.assertIn("only when the final QA verdict is `CHECKLIST_PASSED`", contract_text)
        self.assertIn("only a run whose final QA verdict is `CHECKLIST_PASSED` needs a Phase 6", readme_text)
        for label, text in (("SKILL", skill_text), ("contract", contract_text), ("README", readme_text)):
            with self.subTest(document=label):
                self.assertIn("06-repair-attempt-N", text)
                self.assertIn("06-consolidation-attempt-1", text)

    def test_artifact_format_documents_repair_attempt_range(self) -> None:
        text = ARTIFACT_FORMAT_PATH.read_text(encoding="utf-8")
        self.assertIn("06-repair-attempt-N/", text)
        self.assertIn("N up to the retry limit", text)

    def test_figma_reader_declares_matching_mcp_server_name(self) -> None:
        text = FIGMA_READER_PATH.read_text(encoding="utf-8")
        self.assertIn("mcp__figma-console-mcp__", text)
        self.assertIn("figma-console-mcp MCP server", text)
        self.assertNotIn("configured as `figma-console`", text)

    def test_figma_reader_supports_v2_toolsets_without_figma_call(self) -> None:
        text = FIGMA_READER_PATH.read_text(encoding="utf-8")
        frontmatter = text.split("---", 2)[1]
        tools_line = next(line for line in frontmatter.splitlines() if line.startswith("tools:"))
        allowed = {tool.strip() for tool in tools_line.removeprefix("tools:").split(",")}
        # Exact allowlist: adding figma_call, figma_execute, or any write tool must fail.
        self.assertEqual(
            allowed,
            {
                f"mcp__figma-console-mcp__{name}"
                for name in (
                    "figma_get_file_data",
                    "figma_get_component",
                    "figma_get_component_for_development",
                    "figma_get_styles",
                    "figma_get_variables",
                    "figma_capture_screenshot",
                    "figma_get_design_system_kit",
                    "figma_enable_toolsets",
                )
            },
        )
        self.assertIn("Never call `figma_call`", text)
        self.assertIn("Never enable a toolset other than `inspect`", text)
        self.assertIn("`inspect` toolset", text)
        self.assertIn("FIGMA_TOOLSETS", text)
        self.assertIn("inspect toolset unavailable", text)
        self.assertIn(
            "For `inspect toolset unavailable`, replace the `Action required:` line with: Add `inspect` to `FIGMA_TOOLSETS`",
            text,
        )

    def test_readme_documents_figma_console_mcp_v2_toolset_requirement(self) -> None:
        readme_text = README_PATH.read_text(encoding="utf-8")
        self.assertIn("FIGMA_TOOLSETS", readme_text)
        self.assertIn("`inspect` toolset", readme_text)

    def test_checker_and_pipeline_agree_on_recheck_scope(self) -> None:
        checker = CHECKER_PATH.read_text(encoding="utf-8")
        skill = SKILL_PATH.read_text(encoding="utf-8")
        self.assertIn("Recheck: CHANGES | FULL", checker)
        self.assertIn("Use `FULL` when you are not sure", checker)
        self.assertIn("Anything but exactly `CHANGES` is `FULL`", skill)
        self.assertIn("The first attempt is always `FULL`", skill)
        self.assertIn("No requirement was lost", checker)
        self.assertIn("also do checks 1, 2, and 4 of scope `CHANGES`", checker)

    def test_one_correction_pass_applies_findings_and_recommendations(self) -> None:
        self.assertIn("fix every finding and apply the consolidation recommendations in the same pass", SKILL_PATH.read_text(encoding="utf-8"))
        self.assertIn("Never consolidate after a repair", SKILL_PATH.read_text(encoding="utf-8"))
        self.assertIn("## Correcting After QA", AUTHOR_PATH.read_text(encoding="utf-8"))


class SharedStandardsContractTests(unittest.TestCase):
    def standards(self) -> str:
        return SHARED_STANDARDS_PATH.read_text(encoding="utf-8")

    def agent(self, name: str) -> str:
        return (REPOSITORY_ROOT / "agents" / f"{name}.md").read_text(encoding="utf-8")

    def test_standards_use_real_code_fences(self) -> None:
        self.assertNotIn("\\```", self.standards())

    def test_standards_audience_covers_every_prd_agent(self) -> None:
        intro = self.standards().split("---", 1)[0]
        for name in STANDARDS_READER_AGENTS:
            with self.subTest(agent=name):
                self.assertIn(f"`{name}`", intro)

    def test_standards_ask_user_when_roles_file_or_prd_root_is_ambiguous(self) -> None:
        text = self.standards()
        for term in (
            "ROLES_FILE_AMBIGUOUS",
            "Which roles file should I use: <path 1> or <path 2>?",
            "`Roles path: <answer>`",
            "PRD_ROOT_AMBIGUOUS",
            "Which PRD root should I use: <path 1> or <path 2>?",
            "`PRD root: <answer>`",
            "`**/business-requirements/`, `**/prd/`",
            "the outer directory is the root",
        ):
            with self.subTest(term=term):
                self.assertIn(term, text)
        self.assertNotIn("Each workspace contains exactly one such file", text)

    def test_standards_define_unnumbered_heading_levels(self) -> None:
        text = self.standards()
        self.assertIn("## Headings", text)
        self.assertIn("Do not number headings", text)
        self.assertIn("Never go deeper than H4", text)

    def test_standards_keep_clickup_field_generic(self) -> None:
        text = self.standards()
        self.assertIn("a single absolute `https://` URL", text)
        self.assertNotIn("app.clickup.com", text)

    def test_standards_link_related_documents_with_filename_fallback(self) -> None:
        text = self.standards()
        self.assertIn("`[Document Title](https://…)`", text)
        self.assertIn("write its exact filename in backticks", text)
        self.assertIn("Never link to `.md` files", text)

    def test_standards_allow_position_and_layout_but_not_styling(self) -> None:
        text = self.standards()
        self.assertIn("**Position and layout are allowed**", text)
        self.assertIn("**Do not document** spacing, alignment, colours, fonts, sizes, or other styling", text)
        self.assertNotIn("Do not document** position", text)

    def test_standards_keep_verbatim_copy_and_flag_modal_words(self) -> None:
        text = self.standards()
        self.assertIn("### Verbatim Copy", text)
        self.assertIn("Verbatim copy stays word for word", text)
        self.assertIn("confirm the wording", text)

    def test_standards_hold_rules_the_checker_enforces(self) -> None:
        text = self.standards()
        self.assertIn("## Role Names", text)
        self.assertIn("In User Access, enclose every role name in backticks", text)
        self.assertIn("write \"user\" or \"users\" instead of the role name", text)
        self.assertIn("no added qualifiers", text)
        self.assertIn("No vague quality adjectives", text)

    def test_standards_define_out_of_scope_and_open_questions(self) -> None:
        text = self.standards()
        self.assertIn("## Out of Scope Section", text)
        self.assertIn("Never invent exclusions", text)
        self.assertIn("## Open Questions Section", text)
        self.assertIn("`1. <question> — Affects: <section or rule group>`", text)
        self.assertIn("Never guess an answer to fill a gap", text)
        self.assertIn("except for items listed in Open Questions", text)

    def test_business_rules_are_the_acceptance_criteria(self) -> None:
        text = self.standards()
        self.assertIn("Business Rules are the acceptance criteria", text)
        self.assertIn("Do not add a separate acceptance-criteria section", text)
        self.assertIn("Given/When/Then", text)

    def test_standards_define_dynamic_variable_rules(self) -> None:
        text = self.standards()
        self.assertIn("## Dynamic Variables Section", text)
        for term in ("`{lower_snake_case}`", "`Omit line`", "`Do not send`", "Never blank", "`## Content Parameters`"):
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_agents_resolve_standards_from_pipeline_skill(self) -> None:
        for name in STANDARDS_READER_AGENTS:
            text = self.agent(name)
            with self.subTest(agent=name):
                self.assertNotIn(OLD_STANDARDS_PATH, text)
                for path in STANDARDS_LOOKUP_PATHS:
                    self.assertIn(path, text)
                self.assertLess(text.index(STANDARDS_LOOKUP_PATHS[0]), text.index(STANDARDS_LOOKUP_PATHS[1]))

    def test_skill_resolves_standards_from_loaded_skill_root(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        self.assertNotIn(OLD_STANDARDS_PATH, text)
        self.assertIn("`<absolute-loaded-skill-root>/references/prd-shared-authoring-standards.md`", text)

    def test_author_links_related_documents(self) -> None:
        text = self.agent("prd-author")
        self.assertNotIn("No links to related documents", text)
        self.assertIn("`Cross-Document References`", text)
        analyzer = self.agent("prd-context-role-analyzer")
        self.assertNotIn("must not appear as links", analyzer)
        self.assertIn("clickup-page: <URL or none>", analyzer)

    def test_author_lists_the_exact_sections_of_each_document_type(self) -> None:
        text = self.agent("prd-author")
        table = text.split("## Document Structure", 1)[1].split("## Sections of Every Type", 1)[0]
        rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in table.splitlines() if line.startswith("|")]
        header, body = rows[0][1:], rows[2:]
        self.assertEqual(header, list(DOCUMENT_SECTIONS))
        for column, (document_type, sections) in enumerate(DOCUMENT_SECTIONS.items(), start=1):
            with self.subTest(document_type=document_type):
                self.assertEqual([row[column].removesuffix(" (if any)") for row in body if row[column]], sections)
                self.assertIn(f"\n## {document_type}\n", text)
        self.assertEqual(set(DOCUMENT_SECTIONS), validator.ALLOWED_DOCUMENT_TYPES - {"UNKNOWN"})

    def test_author_returns_handoff_block(self) -> None:
        text = self.agent("prd-author")
        self.assertIn("`AUTHOR_COMPLETE`", text)
        self.assertIn("`AUTHOR_NEEDS_INPUT`", text)

    def test_author_uses_dynamic_variables_heading(self) -> None:
        self.assertNotIn("Content Parameters", self.agent("prd-author"))
        self.assertIn("`## Content Parameters` heading is a finding", self.agent("prd-consistency-checker"))

    def test_use_case_author_never_invents_success_metric(self) -> None:
        text = self.agent("prd-author")
        self.assertIn("**Success Metric:**", text)
        self.assertIn("Never invent a metric or number", text)

    def test_ambiguity_statuses_flow_through_agents_pipeline_and_validator(self) -> None:
        self.assertIn("PRD_ROOT_AMBIGUOUS", self.agent("prd-planner"))
        self.assertIn("ROLES_FILE_AMBIGUOUS", self.agent("prd-context-role-analyzer"))
        skill = SKILL_PATH.read_text(encoding="utf-8")
        plan = skill.split("### Phase 1: PLAN", 1)[1].split("### Phase 2:", 1)[0]
        context = skill.split("### Phase 2:", 1)[1].split("### Phase 3:", 1)[0]
        self.assertIn("PRD_ROOT_AMBIGUOUS", plan)
        self.assertIn("ROLES_FILE_AMBIGUOUS", context)
        contract = CONTRACT_PATH.read_text(encoding="utf-8")
        for code in ("PRD_ROOT_AMBIGUOUS", "ROLES_FILE_AMBIGUOUS"):
            with self.subTest(code=code):
                self.assertIn(f"`{code}`", contract)
                self.assertIn(code, validator.ALLOWED_ERROR_CODES)
        self.assertIn("PRD_ROOT_AMBIGUOUS", validator.EARLY_TERMINAL_RULES["PLAN"][1])
        self.assertIn("ROLES_FILE_AMBIGUOUS", validator.EARLY_TERMINAL_RULES["CONTEXT"][1])

    def test_pipeline_requires_author_complete_first_line(self) -> None:
        skill = SKILL_PATH.read_text(encoding="utf-8")
        author = skill.split("### Phase 4: AUTHOR", 1)[1].split("### Phase 5:", 1)[0]
        self.assertIn("trimmed first line is `AUTHOR_COMPLETE`", author)
        self.assertIn("`AUTHOR_NEEDS_INPUT`", author)

    def test_figma_reader_reports_placement_without_measurements(self) -> None:
        text = FIGMA_READER_PATH.read_text(encoding="utf-8")
        self.assertIn("| **Placement** |", text)
        self.assertNotIn("element positioning", text)
        never = next(line for line in text.splitlines() if line.startswith("**Never report**"))
        for banned in ("spacing", "alignment", "coordinates", "colours"):
            with self.subTest(banned=banned):
                self.assertIn(banned, never)


class RunValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.run_dir = Path(self.temp_dir.name) / "run"

    def write_phase(
        self,
        run_dir: Path,
        directory: str,
        *,
        phase: str,
        status: str = "SUCCESS",
        error_code: str = "NONE",
        target_path: object = "/workspace/prd/reset-password.md",
        document_type: str = "Use Case",
        mode: str = "CREATE",
        retry_count: int = 0,
        retry_limit: int | None = None,
        consolidation_attempts: int = 0,
        qa_verdict: str = "NOT_RUN",
        complexity: str | None = None,
    ) -> None:
        phase_dir = run_dir / directory
        phase_dir.mkdir(parents=True, exist_ok=True)
        if retry_limit is None:
            retry_limit = 0 if complexity is None else 1 if complexity != "Complex" else 2
        manifest = {
            "schema_version": "1.2",
            "run_id": "prd-test-run",
            "phase": phase,
            "phase_number": int(directory.split("-")[0]),
            "agent": "prd-pipeline",
            "status": status,
            "document_type": document_type,
            "mode": mode,
            "complexity": complexity or "UNKNOWN",
            "target_path": target_path,
            "artifact_dir": str(run_dir.resolve()),
            "completed_checks": ["fixture check"],
            "unresolved_items": [],
            "next_agent": "prd-pipeline" if not directory.startswith("07-") else "STOP",
            "error_code": error_code,
            "error_details": "NONE" if error_code == "NONE" else "fixture failure",
            "retry_count": retry_count,
            "retry_limit": retry_limit,
            "consolidation_attempts": consolidation_attempts,
            "qa_verdict": qa_verdict,
            "terminal": directory.startswith("07-"),
            "artifacts": [{"path": "content.md", "type": "content"}],
        }
        if directory == "03-design":
            manifest["design_source"] = "NONE" if status == "SKIPPED" else "FIGMA"
        if directory == "07-summary":
            manifest["design_drift"] = "NOT_APPLICABLE"
        if phase == "QA":
            manifest.update(qa_scope="FULL", recheck_scope="FULL")
        if phase == "REPAIR" and status == "SUCCESS":
            manifest["artifacts"].append({"path": "changes.diff", "type": "diff"})
            (phase_dir / "changes.diff").write_text("--- before.md\n+++ target\n", encoding="utf-8")
        (phase_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        handoff = "\n".join(
            (
                f"STATUS: {status}",
                "AGENT: prd-pipeline",
                f"PHASE: {phase}",
                f"DOCUMENT_TYPE: {document_type}",
                f"MODE: {mode}",
                f"TARGET_PATH: {target_path}",
                f"ARTIFACT_DIR: {run_dir.resolve()}",
                "COMPLETED_CHECKS: fixture check",
                "UNRESOLVED_ITEMS: NONE",
                f"NEXT_AGENT: {'prd-pipeline' if not directory.startswith('07-') else 'STOP'}",
                f"ERROR_CODE: {error_code}",
                f"ERROR_DETAILS: {'NONE' if error_code == 'NONE' else 'fixture failure'}",
            )
        )
        body = (
            "No design links supplied."
            if directory == "03-design" and status == "SKIPPED"
            else "No repair required after QA pass."
            if directory == "06-repair-skipped" and status == "SKIPPED"
            else "Worker output."
        )
        (phase_dir / "content.md").write_text(f"{handoff}\n\n{body}\n", encoding="utf-8")

    def make_successful_run(
        self,
        *,
        document_type: str = "Use Case",
        mode: str = "CREATE",
        qa_attempts: int = 1,
        complexity: str | None = None,
    ) -> Path:
        resolved_complexity = complexity or "Simple"
        self.write_phase(self.run_dir, "00-load", phase="LOAD", document_type=document_type, mode=mode, complexity="UNKNOWN", retry_limit=0)
        self.write_phase(self.run_dir, "01-plan", phase="PLAN", document_type=document_type, mode=mode, complexity=resolved_complexity)
        self.write_phase(self.run_dir, "02-context", phase="CONTEXT", document_type=document_type, mode=mode, complexity=resolved_complexity)
        self.write_phase(self.run_dir, "03-design", phase="DESIGN", status="SKIPPED", document_type=document_type, mode=mode, complexity=resolved_complexity)
        self.write_phase(self.run_dir, "04-author", phase="AUTHOR", document_type=document_type, mode=mode, complexity=resolved_complexity)
        for attempt in range(1, qa_attempts + 1):
            self.write_phase(
                self.run_dir,
                f"05-qa-attempt-{attempt}",
                phase="QA",
                document_type=document_type,
                mode=mode,
                qa_verdict="CHECKLIST_PASSED",
                retry_count=attempt - 1,
                complexity=resolved_complexity,
            )
        self.write_phase(
            self.run_dir,
            "06-repair-skipped",
            phase="REPAIR",
            status="SKIPPED",
            document_type=document_type,
            mode=mode,
            qa_verdict="CHECKLIST_PASSED",
            complexity=resolved_complexity,
        )
        self.write_phase(
            self.run_dir,
            "07-summary",
            phase="REPORT",
            document_type=document_type,
            mode=mode,
            qa_verdict="CHECKLIST_PASSED",
            complexity=resolved_complexity,
        )
        return self.run_dir

    def make_early_terminal_run(
        self,
        failure_directory: str,
        *,
        phase: str,
        error_code: str,
        status: str = "FAILED",
    ) -> Path:
        phases = (
            ("00-load", "LOAD", "UNKNOWN"),
            ("01-plan", "PLAN", "Simple"),
            ("02-context", "CONTEXT", "Simple"),
            ("03-design", "DESIGN", "Simple"),
            ("04-author", "AUTHOR", "Simple"),
        )
        for directory, phase_name, complexity in phases:
            is_failure = directory == failure_directory
            self.write_phase(
                self.run_dir,
                directory,
                phase=phase_name,
                status=status if is_failure else "SUCCESS",
                error_code=error_code if is_failure else "NONE",
                complexity=complexity,
                retry_limit=0 if complexity == "UNKNOWN" else 1,
            )
            if is_failure:
                break
        self.write_phase(
            self.run_dir,
            "07-summary",
            phase="REPORT",
            status=status,
            error_code=error_code,
            complexity="UNKNOWN" if failure_directory == "00-load" else "Simple",
            retry_limit=0 if failure_directory == "00-load" else 1,
        )
        return self.run_dir

    def read_manifest(self, directory: str) -> dict[str, object]:
        return json.loads((self.run_dir / directory / "manifest.json").read_text(encoding="utf-8"))

    def update_manifest(self, directory: str, **updates: object) -> None:
        manifest = self.read_manifest(directory)
        manifest.update(updates)
        phase_dir = self.run_dir / directory
        (phase_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        content_path = phase_dir / "content.md"
        content_lines = content_path.read_text(encoding="utf-8").splitlines()
        handoff_keys = {
            "status": "STATUS",
            "agent": "AGENT",
            "phase": "PHASE",
            "document_type": "DOCUMENT_TYPE",
            "mode": "MODE",
            "target_path": "TARGET_PATH",
            "artifact_dir": "ARTIFACT_DIR",
            "completed_checks": "COMPLETED_CHECKS",
            "unresolved_items": "UNRESOLVED_ITEMS",
            "next_agent": "NEXT_AGENT",
            "error_code": "ERROR_CODE",
            "error_details": "ERROR_DETAILS",
        }
        for manifest_key, field in handoff_keys.items():
            if manifest_key not in updates:
                continue
            value = manifest[manifest_key]
            rendered = ";".join(str(item) for item in value) if isinstance(value, list) and value else ("NONE" if isinstance(value, list) else str(value))
            content_lines = [f"{field}: {rendered}" if line.startswith(f"{field}:") else line for line in content_lines]
        content_path.write_text("\n".join(content_lines) + "\n", encoding="utf-8")

    def update_content(self, directory: str, content: str) -> None:
        (self.run_dir / directory / "content.md").write_text(content, encoding="utf-8")

    def assert_error_code(self, code: str, repository_root: Path | None = None) -> None:
        errors = validator.validate_run(self.run_dir, repository_root)
        self.assertIn(code, {error.code for error in errors})

    def test_early_terminal_failures_accept_contiguous_prefix_and_summary(self) -> None:
        cases = (
            ("00-load", "LOAD", "INPUT_INVALID", "BLOCKED"),
            ("01-plan", "PLAN", "PLAN_INCOMPLETE", "BLOCKED"),
            ("01-plan", "PLAN", "PRD_ROOT_AMBIGUOUS", "BLOCKED"),
            ("02-context", "CONTEXT", "ROLES_FILE_NOT_FOUND", "BLOCKED"),
            ("02-context", "CONTEXT", "ROLES_FILE_AMBIGUOUS", "BLOCKED"),
            ("03-design", "DESIGN", "DESIGN_READ_FAILURE", "FAILED"),
            ("04-author", "AUTHOR", "AUTHOR_WRITE_FAILURE", "FAILED"),
        )
        for index, (directory, phase, error_code, status) in enumerate(cases):
            with self.subTest(phase=phase, error_code=error_code):
                self.make_early_terminal_run(directory, phase=phase, error_code=error_code, status=status)
                self.assertEqual(validator.validate_run(self.run_dir), [])
                self.run_dir = Path(self.temp_dir.name) / f"run-{index}-{directory}"

    def test_author_document_not_found_terminal_run_validates(self) -> None:
        self.make_early_terminal_run("04-author", phase="AUTHOR", error_code="DOCUMENT_NOT_FOUND", status="FAILED")
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_early_terminal_failure_rejects_missing_prefix_phase(self) -> None:
        self.make_early_terminal_run("03-design", phase="DESIGN", error_code="DESIGN_READ_FAILURE")
        for path in (self.run_dir / "02-context").iterdir():
            path.unlink()
        (self.run_dir / "02-context").rmdir()
        self.assert_error_code("invalid_phase_topology")

    def test_early_terminal_failure_rejects_later_phase(self) -> None:
        self.make_early_terminal_run("01-plan", phase="PLAN", error_code="PLAN_INCOMPLETE", status="BLOCKED")
        self.write_phase(self.run_dir, "03-design", phase="DESIGN", status="SKIPPED", complexity="Simple")
        self.assert_error_code("invalid_phase_topology")

    def test_early_terminal_failure_rejects_summary_with_wrong_error_phase(self) -> None:
        self.make_early_terminal_run("02-context", phase="CONTEXT", error_code="ROLES_FILE_NOT_FOUND", status="BLOCKED")
        self.update_manifest("07-summary", error_code="PLAN_INCOMPLETE")
        self.assert_error_code("invalid_terminal_topology")

    def test_early_terminal_failure_rejects_qa_phase_six_and_unapproved_directories(self) -> None:
        cases = (
            ("05-qa-attempt-1", "QA", "SUCCESS", "NONE"),
            ("06-repair-skipped", "REPAIR", "SKIPPED", "NONE"),
            ("08-unapproved", "REPORT", "SUCCESS", "NONE"),
            ("05-qa-attempt-01", "QA", "SUCCESS", "NONE"),
        )
        for directory, phase, status, error_code in cases:
            with self.subTest(directory=directory):
                self.make_early_terminal_run("01-plan", phase="PLAN", error_code="PLAN_INCOMPLETE", status="BLOCKED")
                self.write_phase(self.run_dir, directory, phase=phase, status=status, error_code=error_code, complexity="Simple")
                self.assert_error_code("invalid_phase_topology")
                self.run_dir = Path(self.temp_dir.name) / f"run-{directory}"

    def test_early_terminal_failure_rejects_unapproved_directory_without_manifest(self) -> None:
        self.make_early_terminal_run("01-plan", phase="PLAN", error_code="PLAN_INCOMPLETE", status="BLOCKED")
        (self.run_dir / "08-unapproved").mkdir()
        self.assert_error_code("invalid_phase_topology")

    def test_early_terminal_failure_rejects_non_successful_preceding_base_phase(self) -> None:
        self.make_early_terminal_run("03-design", phase="DESIGN", error_code="DESIGN_READ_FAILURE")
        self.update_manifest("01-plan", status="BLOCKED", error_code="PLAN_INCOMPLETE")
        self.assert_error_code("invalid_terminal_topology")

    def test_early_terminal_failure_rejects_terminal_preceding_base_phase(self) -> None:
        self.make_early_terminal_run("03-design", phase="DESIGN", error_code="DESIGN_READ_FAILURE")
        self.update_manifest("01-plan", terminal=True)
        self.assert_error_code("invalid_terminal_topology")

    def test_early_terminal_failure_rejects_error_on_preceding_base_phase(self) -> None:
        self.make_early_terminal_run("03-design", phase="DESIGN", error_code="DESIGN_READ_FAILURE")
        self.update_manifest("01-plan", error_code="PLAN_INCOMPLETE")
        self.assert_error_code("invalid_terminal_topology")

    def test_early_terminal_failure_rejects_summary_status_mismatch(self) -> None:
        self.make_early_terminal_run("01-plan", phase="PLAN", error_code="PLAN_INCOMPLETE", status="BLOCKED")
        self.update_manifest("07-summary", status="FAILED")
        self.assert_error_code("invalid_terminal_topology")

    def test_early_terminal_failure_requires_terminal_summary(self) -> None:
        self.make_early_terminal_run("01-plan", phase="PLAN", error_code="PLAN_INCOMPLETE", status="BLOCKED")
        self.update_manifest("07-summary", terminal=False)
        self.assert_error_code("invalid_terminal_topology")

    def test_early_terminal_failure_rejects_wrong_phase_error_pairs(self) -> None:
        cases = (
            ("00-load", "LOAD", "PLAN_INCOMPLETE", "FAILED"),
            ("01-plan", "PLAN", "INPUT_INVALID", "BLOCKED"),
            ("02-context", "CONTEXT", "DESIGN_READ_FAILURE", "BLOCKED"),
            ("03-design", "DESIGN", "AUTHOR_WRITE_FAILURE", "FAILED"),
            ("04-author", "AUTHOR", "RISK_ITEMS_FOUND", "FAILED"),
        )
        for directory, phase, error_code, status in cases:
            with self.subTest(phase=phase):
                self.make_early_terminal_run(directory, phase=phase, error_code=error_code, status=status)
                self.assert_error_code("invalid_terminal_topology")
                self.run_dir = Path(self.temp_dir.name) / f"run-{directory}"

    def test_early_terminal_failure_rejects_valid_error_with_wrong_phase_status(self) -> None:
        cases = (
            ("00-load", "LOAD", "INPUT_INVALID", "FAILED"),
            ("01-plan", "PLAN", "PLAN_INCOMPLETE", "FAILED"),
            ("02-context", "CONTEXT", "RISK_ITEMS_FOUND", "FAILED"),
            ("03-design", "DESIGN", "DESIGN_READ_FAILURE", "BLOCKED"),
            ("04-author", "AUTHOR", "AUTHOR_INPUT_INVALID", "BLOCKED"),
        )
        for directory, phase, error_code, status in cases:
            with self.subTest(phase=phase):
                self.make_early_terminal_run(directory, phase=phase, error_code=error_code, status=status)
                self.assert_error_code("invalid_terminal_topology")
                self.run_dir = Path(self.temp_dir.name) / f"run-{directory}"

    def test_early_terminal_failure_rejects_nonterminal_summary_statuses(self) -> None:
        for status in ("SUCCESS", "SKIPPED", "SUCCESS_WITH_WARNINGS", "UNKNOWN"):
            with self.subTest(status=status):
                self.make_early_terminal_run("01-plan", phase="PLAN", error_code="PLAN_INCOMPLETE", status="BLOCKED")
                self.update_manifest("07-summary", status=status)
                self.assert_error_code("invalid_terminal_topology")
                self.run_dir = Path(self.temp_dir.name) / f"run-{status}"

    def test_early_terminal_failure_rejects_invalid_summary_status_with_extra_directory(self) -> None:
        for status in ("SUCCESS", "SKIPPED", "SUCCESS_WITH_WARNINGS", "UNKNOWN"):
            with self.subTest(status=status):
                self.make_early_terminal_run("01-plan", phase="PLAN", error_code="PLAN_INCOMPLETE", status="BLOCKED")
                self.update_manifest("07-summary", status=status)
                self.write_phase(self.run_dir, "08-unapproved", phase="REPORT", status="SUCCESS", complexity="Simple")
                self.assert_error_code("invalid_terminal_topology")
                self.assert_error_code("invalid_phase_topology")
                self.run_dir = Path(self.temp_dir.name) / f"run-extra-{status}"

    def test_successful_use_case_create_passes(self) -> None:
        self.make_successful_run()
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_successful_notification_create_passes(self) -> None:
        self.make_successful_run(document_type="Notification")
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_successful_email_update_passes(self) -> None:
        self.make_successful_run(document_type="Email Template", mode="UPDATE")
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_skipped_figma_with_both_artifacts_passes(self) -> None:
        self.make_successful_run()
        self.assertEqual(validator.validate_run(self.run_dir), [])
        self.assertTrue((self.run_dir / "03-design" / "content.md").read_text(encoding="utf-8"))

    def test_qa_failure_then_successful_repair_passes(self) -> None:
        self.make_successful_run(qa_attempts=2)
        self.update_manifest(
            "05-qa-attempt-1",
            status="SUCCESS",
            error_code="CHECKLIST_FAILED",
            qa_verdict="CHECKLIST_FAILED",
            next_agent="prd-author",
        )
        for path in (self.run_dir / "06-repair-skipped").iterdir():
            path.unlink()
        (self.run_dir / "06-repair-skipped").rmdir()
        self.write_phase(self.run_dir, "06-repair-attempt-1", phase="REPAIR", retry_count=1, complexity="Simple")
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_repair_skipped_phase_is_required(self) -> None:
        self.make_successful_run()
        for path in (self.run_dir / "06-repair-skipped").iterdir():
            path.unlink()
        (self.run_dir / "06-repair-skipped").rmdir()
        self.assert_error_code("invalid_phase_topology")

    def test_passing_final_verdict_accepts_prior_repair_attempts_as_phase_six(self) -> None:
        """Locked rule: a Phase 6 artifact is repair-skipped, consolidation, or a prior repair attempt."""
        self.make_repair_record_run()
        self.assertFalse((self.run_dir / "06-repair-skipped").exists())
        self.assertEqual(validator.validate_run(self.run_dir), [])
        for path in (self.run_dir / "06-repair-attempt-1").iterdir():
            path.unlink()
        (self.run_dir / "06-repair-attempt-1").rmdir()
        self.assert_error_code("invalid_phase_topology")

    def test_consolidation_attempt_has_separate_phase_path_and_count(self) -> None:
        self.make_successful_run(qa_attempts=2)
        self.update_manifest("06-repair-skipped", consolidation_attempts=1)
        self.update_manifest("05-qa-attempt-2", retry_count=0)
        self.write_phase(
            self.run_dir,
            "06-consolidation-attempt-1",
            phase="REPAIR",
            status="SUCCESS",
            consolidation_attempts=1,
            qa_verdict="CHECKLIST_PASSED",
        )
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_checklist_failure_requires_repair_mapping(self) -> None:
        self.make_successful_run(qa_attempts=2)
        self.update_manifest(
            "05-qa-attempt-1",
            status="SUCCESS",
            error_code="CHECKLIST_FAILED",
            qa_verdict="CHECKLIST_FAILED",
            next_agent="prd-planner",
        )
        self.assert_error_code("invalid_qa_repair_mapping")

    def test_two_repair_sequence_requires_contiguous_qa_and_repair_attempts(self) -> None:
        self.make_successful_run(qa_attempts=3, complexity="Complex")
        for path in (self.run_dir / "06-repair-skipped").iterdir():
            path.unlink()
        (self.run_dir / "06-repair-skipped").rmdir()
        for attempt in (1, 2):
            self.update_manifest(
                f"05-qa-attempt-{attempt}",
                status="SUCCESS",
                error_code="CHECKLIST_FAILED",
                qa_verdict="CHECKLIST_FAILED",
                next_agent="prd-author",
            )
            self.write_phase(self.run_dir, f"06-repair-attempt-{attempt}", phase="REPAIR", retry_count=attempt, complexity="Complex")
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_recheck_of_changes_needs_wording_only_findings(self) -> None:
        self.make_repair_record_run()
        self.update_manifest("05-qa-attempt-1", recheck_scope="CHANGES")
        self.update_manifest("05-qa-attempt-2", qa_scope="CHANGES")
        self.assertEqual(validator.validate_run(self.run_dir), [])
        self.update_manifest("05-qa-attempt-2", qa_scope="FULL")
        self.assertEqual(validator.validate_run(self.run_dir), [], "a full recheck is always allowed")
        self.update_manifest("05-qa-attempt-1", recheck_scope="FULL")
        self.update_manifest("05-qa-attempt-2", qa_scope="CHANGES")
        self.assert_error_code("invalid_qa_scope")

    def test_first_qa_attempt_is_always_full(self) -> None:
        self.make_successful_run()
        self.update_manifest("05-qa-attempt-1", qa_scope="CHANGES")
        self.assert_error_code("invalid_qa_scope")

    def test_qa_scopes_are_required(self) -> None:
        self.make_repair_record_run()
        self.update_manifest("05-qa-attempt-1", recheck_scope=None)
        self.assert_error_code("invalid_recheck_scope")
        self.update_manifest("05-qa-attempt-2", qa_scope="PARTIAL")
        self.assert_error_code("invalid_qa_scope")

    def test_correction_must_record_its_diff(self) -> None:
        self.make_repair_record_run()
        self.update_manifest("06-repair-attempt-1", artifacts=[{"path": "content.md", "type": "content"}])
        self.assert_error_code("missing_changes_diff")

    def test_consolidation_after_a_repair_is_rejected(self) -> None:
        self.make_successful_run(qa_attempts=3, complexity="Complex")
        for path in (self.run_dir / "06-repair-skipped").iterdir():
            path.unlink()
        (self.run_dir / "06-repair-skipped").rmdir()
        self.update_manifest("05-qa-attempt-1", error_code="CHECKLIST_FAILED", qa_verdict="CHECKLIST_FAILED", next_agent="prd-author")
        self.write_phase(self.run_dir, "06-repair-attempt-1", phase="REPAIR", retry_count=1, complexity="Complex")
        self.write_phase(self.run_dir, "06-consolidation-attempt-1", phase="REPAIR", consolidation_attempts=1, complexity="Complex")
        self.update_manifest("05-qa-attempt-3", retry_count=1)
        errors = validator.validate_run(self.run_dir)
        self.assertEqual([error.code for error in errors], ["invalid_phase_topology"])
        self.assertIn("consolidation cannot follow a repair", errors[0].message)

    def test_qa_attempt_gap_is_rejected(self) -> None:
        self.make_successful_run(qa_attempts=2)
        (self.run_dir / "05-qa-attempt-2").rename(self.run_dir / "05-qa-attempt-3")
        self.assert_error_code("invalid_phase_topology")

    def test_leading_zero_qa_attempt_is_rejected_without_crash(self) -> None:
        self.make_successful_run()
        (self.run_dir / "05-qa-attempt-1").rename(self.run_dir / "05-qa-attempt-01")
        self.assert_error_code("invalid_phase_topology")

    def test_repair_retry_count_bypass_is_rejected(self) -> None:
        self.make_successful_run(qa_attempts=2)
        self.update_manifest("05-qa-attempt-1", status="SUCCESS", error_code="CHECKLIST_FAILED", qa_verdict="CHECKLIST_FAILED", next_agent="prd-author")
        for path in (self.run_dir / "06-repair-skipped").iterdir():
            path.unlink()
        (self.run_dir / "06-repair-skipped").rmdir()
        self.write_phase(self.run_dir, "06-repair-attempt-1", phase="REPAIR", retry_count=0, complexity="Simple")
        self.assert_error_code("invalid_retry_count")

    def test_successful_terminal_requires_passing_final_qa_topology(self) -> None:
        self.make_successful_run()
        self.update_manifest("05-qa-attempt-1", error_code="CHECKLIST_FAILED", qa_verdict="CHECKLIST_FAILED", next_agent="prd-author")
        self.assert_error_code("invalid_success_terminal_topology")

    def test_clean_qa_topology_rejects_non_success_summary_statuses(self) -> None:
        for status in ("SKIPPED", "SUCCESS_WITH_WARNINGS", "BLOCKED", "FAILED"):
            with self.subTest(status=status):
                self.make_successful_run()
                self.update_manifest("07-summary", status=status)
                self.assert_error_code("invalid_success_terminal_topology")
                self.run_dir = Path(self.temp_dir.name) / f"run-{status}"

    def test_qa_path_rejects_unknown_and_malformed_phase_directories(self) -> None:
        for directory in ("08-unapproved", "05-qa-attempt-01", "06-repair-attempt-01"):
            with self.subTest(directory=directory):
                self.make_successful_run()
                self.write_phase(self.run_dir, directory, phase="QA", complexity="Simple")
                self.assert_error_code("invalid_phase_topology")
                self.run_dir = Path(self.temp_dir.name) / f"run-{directory}"

    def test_canonical_directories_require_matching_phase_and_number(self) -> None:
        self.make_successful_run()
        self.write_phase(self.run_dir, "06-repair-attempt-1", phase="REPAIR", retry_count=1, complexity="Simple")
        self.write_phase(
            self.run_dir,
            "06-consolidation-attempt-1",
            phase="REPAIR",
            consolidation_attempts=1,
            complexity="Simple",
        )
        expected_bindings = {
            "00-load": ("LOAD", 0),
            "01-plan": ("PLAN", 1),
            "02-context": ("CONTEXT", 2),
            "03-design": ("DESIGN", 3),
            "04-author": ("AUTHOR", 4),
            "05-qa-attempt-1": ("QA", 5),
            "06-repair-skipped": ("REPAIR", 6),
            "06-repair-attempt-1": ("REPAIR", 6),
            "06-consolidation-attempt-1": ("REPAIR", 6),
            "07-summary": ("REPORT", 7),
        }
        for directory, (phase, phase_number) in expected_bindings.items():
            with self.subTest(directory=directory, field="phase"):
                self.update_manifest(directory, phase="WRONG")
                self.assert_error_code("invalid_phase_binding")
                self.update_manifest(directory, phase=phase)
            with self.subTest(directory=directory, field="phase_number"):
                self.update_manifest(directory, phase_number=phase_number + 1)
                self.assert_error_code("invalid_phase_binding")
                self.update_manifest(directory, phase_number=phase_number)

    def make_exhausted_run(self, complexity: str) -> Path:
        retry_limit = 1 if complexity == "Simple" else 2
        self.make_successful_run(qa_attempts=retry_limit + 1, complexity=complexity)
        for path in (self.run_dir / "06-repair-skipped").iterdir():
            path.unlink()
        (self.run_dir / "06-repair-skipped").rmdir()
        for attempt in range(1, retry_limit + 1):
            self.update_manifest(
                f"05-qa-attempt-{attempt}",
                status="SUCCESS",
                error_code="CHECKLIST_FAILED",
                qa_verdict="CHECKLIST_FAILED",
                next_agent="prd-author",
            )
            self.write_phase(
                self.run_dir,
                f"06-repair-attempt-{attempt}",
                phase="REPAIR",
                retry_count=attempt,
                complexity=complexity,
            )
        self.update_manifest(
            f"05-qa-attempt-{retry_limit + 1}",
            status="SUCCESS",
            error_code="CHECKLIST_FAILED",
            qa_verdict="CHECKLIST_FAILED",
            next_agent="prd-author",
            retry_count=retry_limit,
        )
        self.update_manifest(
            "07-summary",
            status="FAILED",
            error_code="QA_RETRY_EXHAUSTED",
            qa_verdict="CHECKLIST_FAILED",
            retry_count=retry_limit,
        )
        return self.run_dir

    def test_simple_exhausted_terminal_allows_consumed_repair_topology(self) -> None:
        self.make_exhausted_run("Simple")
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_complex_exhausted_terminal_allows_consumed_repair_topology(self) -> None:
        self.make_exhausted_run("Complex")
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_exhausted_terminal_rejects_no_repair_with_fabricated_retry_count(self) -> None:
        self.make_successful_run()
        self.update_manifest(
            "05-qa-attempt-1",
            status="SUCCESS",
            error_code="CHECKLIST_FAILED",
            qa_verdict="CHECKLIST_FAILED",
            next_agent="prd-author",
            retry_count=1,
        )
        self.update_manifest(
            "07-summary",
            status="FAILED",
            error_code="QA_RETRY_EXHAUSTED",
            qa_verdict="CHECKLIST_FAILED",
            retry_count=1,
        )
        self.assert_error_code("invalid_failed_terminal_topology")

    def test_exhausted_terminal_rejects_fabricated_summary_retry_count(self) -> None:
        self.make_exhausted_run("Simple")
        self.update_manifest("07-summary", retry_count=0)
        self.assert_error_code("invalid_failed_terminal_topology")

    def test_consolidation_regression_terminal_allows_failed_final_qa_topology(self) -> None:
        self.make_successful_run(qa_attempts=2)
        self.update_manifest("05-qa-attempt-1", retry_count=0)
        self.update_manifest("05-qa-attempt-2", status="SUCCESS", error_code="CHECKLIST_FAILED", qa_verdict="CHECKLIST_FAILED", next_agent="prd-author", retry_count=0)
        self.update_manifest("06-repair-skipped", consolidation_attempts=1)
        self.update_manifest("05-qa-attempt-2", retry_count=0)
        self.write_phase(self.run_dir, "06-consolidation-attempt-1", phase="REPAIR", status="SUCCESS", consolidation_attempts=1, qa_verdict="CHECKLIST_PASSED")
        self.update_manifest("07-summary", status="FAILED", error_code="CONSOLIDATION_REGRESSION", qa_verdict="CHECKLIST_FAILED")
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_no_figma_early_terminal_run_validates(self) -> None:
        self.make_early_terminal_run("04-author", phase="AUTHOR", error_code="AUTHOR_INPUT_INVALID", status="FAILED")
        self.update_manifest("03-design", status="SKIPPED", design_source="NONE")
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_blocking_qa_terminal_without_phase_six_validates(self) -> None:
        cases = (
            ("BLOCKED", "ROLES_FILE_NOT_FOUND"),
            ("BLOCKED", "ROLES_FILE_AMBIGUOUS"),
            ("FAILED", "DOCUMENT_NOT_FOUND"),
            ("FAILED", "INPUT_INVALID"),
        )
        for index, (status, error_code) in enumerate(cases):
            with self.subTest(error_code=error_code):
                self.make_successful_run()
                for path in (self.run_dir / "06-repair-skipped").iterdir():
                    path.unlink()
                (self.run_dir / "06-repair-skipped").rmdir()
                self.update_manifest("05-qa-attempt-1", status=status, error_code=error_code, next_agent="STOP")
                self.update_manifest("07-summary", status=status, error_code=error_code, next_agent="STOP")
                self.assertEqual(validator.validate_run(self.run_dir), [])
                self.run_dir = Path(self.temp_dir.name) / f"run-blocking-qa-{index}"

    def test_report_validation_failure_after_clean_qa_validates(self) -> None:
        self.make_successful_run()
        self.update_manifest("07-summary", status="FAILED", error_code="VALIDATION_FAILED", next_agent="STOP")
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_report_validation_failure_requires_clean_qa(self) -> None:
        self.make_successful_run()
        self.update_manifest("05-qa-attempt-1", status="FAILED", error_code="INPUT_INVALID", next_agent="STOP")
        self.update_manifest("07-summary", status="FAILED", error_code="VALIDATION_FAILED", next_agent="STOP")
        self.assert_error_code("invalid_failed_terminal_topology")

    def make_qa_validation_failure_run(self) -> Path:
        """Build a QA-stage VALIDATION_FAILED tree with no Phase 6 artifact."""
        self.make_successful_run()
        for path in (self.run_dir / "06-repair-skipped").iterdir():
            path.unlink()
        (self.run_dir / "06-repair-skipped").rmdir()
        self.update_manifest(
            "05-qa-attempt-1",
            status="FAILED",
            error_code="VALIDATION_FAILED",
            qa_verdict="NOT_RUN",
            terminal=False,
            next_agent="STOP",
        )
        self.update_manifest(
            "07-summary",
            status="FAILED",
            error_code="VALIDATION_FAILED",
            qa_verdict="NOT_RUN",
            terminal=True,
            next_agent="STOP",
        )
        return self.run_dir

    def test_qa_validation_failure_without_phase_six_validates(self) -> None:
        self.make_qa_validation_failure_run()
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_qa_validation_failure_requires_stop_qa_next_agent(self) -> None:
        self.make_qa_validation_failure_run()
        self.update_manifest("05-qa-attempt-1", next_agent="prd-pipeline")
        errors = validator.validate_run(self.run_dir)
        self.assertIn("invalid_failed_terminal_topology", {error.code for error in errors})

    def test_qa_validation_failure_requires_stop_summary(self) -> None:
        self.make_qa_validation_failure_run()
        self.update_manifest("07-summary", next_agent="prd-pipeline")
        self.assert_error_code("invalid_failed_terminal_topology")

    def test_qa_validation_failure_requires_nonterminal_qa_manifest(self) -> None:
        self.make_qa_validation_failure_run()
        self.update_manifest("05-qa-attempt-1", terminal=True)
        self.assert_error_code("invalid_failed_terminal_topology")

    def test_qa_validation_failure_requires_failed_qa_manifest(self) -> None:
        self.make_qa_validation_failure_run()
        self.update_manifest("05-qa-attempt-1", status="SUCCESS")
        self.assert_error_code("invalid_failed_terminal_topology")

    def test_qa_validation_failure_with_phase_six_pair_is_rejected(self) -> None:
        self.make_qa_validation_failure_run()
        self.write_phase(self.run_dir, "06-repair-skipped", phase="REPAIR", status="SKIPPED")
        self.assert_error_code("invalid_failed_terminal_topology")

    def test_qa_path_rejects_non_successful_base_phase(self) -> None:
        self.make_successful_run()
        self.update_manifest("02-context", status="BLOCKED", error_code="ROLES_FILE_NOT_FOUND")
        self.assert_error_code("invalid_terminal_topology")

    def test_qa_path_rejects_terminal_base_phase(self) -> None:
        self.make_successful_run()
        self.update_manifest("04-author", terminal=True)
        self.assert_error_code("invalid_terminal_topology")

    def test_qa_path_accepts_warned_figma_phase(self) -> None:
        self.make_successful_run()
        self.update_manifest("03-design", status="SUCCESS_WITH_WARNINGS", design_source="FIGMA")
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_success_summary_requires_terminal_stop_and_no_error(self) -> None:
        cases = (
            {"terminal": False},
            {"error_code": "INPUT_INVALID"},
            {"next_agent": "prd-author"},
        )
        for index, updates in enumerate(cases):
            with self.subTest(updates=updates):
                self.make_successful_run()
                self.update_manifest("07-summary", **updates)
                self.assert_error_code("invalid_success_terminal_topology")
                self.run_dir = Path(self.temp_dir.name) / f"run-summary-{index}"

    def make_repair_record_run(self) -> None:
        self.make_successful_run(qa_attempts=2, complexity="Complex")
        self.update_manifest("05-qa-attempt-1", status="SUCCESS", error_code="CHECKLIST_FAILED", qa_verdict="CHECKLIST_FAILED", next_agent="prd-author")
        for path in (self.run_dir / "06-repair-skipped").iterdir():
            path.unlink()
        (self.run_dir / "06-repair-skipped").rmdir()
        self.write_phase(self.run_dir, "06-repair-attempt-1", phase="REPAIR", retry_count=1, complexity="Complex")

    def assert_body_required(self, directory: str) -> None:
        content = (self.run_dir / directory / "content.md").read_text(encoding="utf-8")
        self.update_content(directory, content.split("\n\n", 1)[0] + "\n\n")
        self.assert_error_code("missing_content_body")

    def test_repair_record_phases_require_content_body(self) -> None:
        directories = ("04-author", "05-qa-attempt-1", "06-repair-attempt-1", "07-summary")
        for index, directory in enumerate(directories):
            with self.subTest(directory=directory):
                self.make_repair_record_run()
                self.assert_body_required(directory)
                self.run_dir = Path(self.temp_dir.name) / f"run-repair-body-{index}"

    def test_consolidation_phase_requires_content_body(self) -> None:
        self.make_successful_run(qa_attempts=2)
        self.update_manifest("06-repair-skipped", consolidation_attempts=1)
        self.update_manifest("05-qa-attempt-2", retry_count=0)
        self.write_phase(self.run_dir, "06-consolidation-attempt-1", phase="REPAIR", consolidation_attempts=1, qa_verdict="CHECKLIST_PASSED")
        self.assert_body_required("06-consolidation-attempt-1")

    def test_non_record_phases_allow_empty_body(self) -> None:
        self.make_successful_run()
        for directory in ("01-plan", "02-context"):
            content = (self.run_dir / directory / "content.md").read_text(encoding="utf-8")
            self.update_content(directory, content.split("\n\n", 1)[0] + "\n\n")
        self.assertNotIn("missing_content_body", {error.code for error in validator.validate_run(self.run_dir)})

    def test_artifact_symlink_escaping_phase_directory_is_rejected(self) -> None:
        self.make_successful_run()
        outside = Path(self.temp_dir.name) / "outside.md"
        outside.write_text("secret", encoding="utf-8")
        (self.run_dir / "01-plan" / "linked.md").symlink_to(outside)
        self.update_manifest(
            "01-plan",
            artifacts=[{"path": "content.md", "type": "content"}, {"path": "linked.md", "type": "evidence"}],
        )
        self.assert_error_code("invalid_artifact_path")

    def test_artifact_inside_phase_directory_still_validates(self) -> None:
        self.make_successful_run()
        (self.run_dir / "01-plan" / "evidence.md").write_text("evidence", encoding="utf-8")
        self.update_manifest(
            "01-plan",
            artifacts=[{"path": "content.md", "type": "content"}, {"path": "evidence.md", "type": "evidence"}],
        )
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_missing_manifest_reports_error_without_crash(self) -> None:
        self.make_early_terminal_run("01-plan", phase="PLAN", error_code="PLAN_INCOMPLETE", status="BLOCKED")
        (self.run_dir / "01-plan" / "manifest.json").unlink()
        self.assert_error_code("missing_manifest")

    def test_unparseable_manifest_reports_error_without_crash(self) -> None:
        self.make_successful_run()
        (self.run_dir / "02-context" / "manifest.json").write_text("{not json", encoding="utf-8")
        self.assert_error_code("invalid_json")

    def test_non_utf8_content_reports_error_without_crash(self) -> None:
        self.make_successful_run()
        (self.run_dir / "04-author" / "content.md").write_bytes(b"\xff\xfe\x00\x01invalid")
        self.assert_error_code("invalid_content")

    def test_relative_target_path_is_rejected(self) -> None:
        self.make_successful_run()
        self.update_manifest("04-author", target_path="relative/target.md")
        self.assert_error_code("relative_target_path")

    def test_cross_phase_binding_rejects_target_path_drift(self) -> None:
        self.make_successful_run()
        self.update_manifest("04-author", target_path="/workspace/prd/other-target.md")
        self.assert_error_code("cross_phase_mismatch")

    def test_cross_phase_binding_rejects_document_type_drift(self) -> None:
        self.make_successful_run()
        self.update_manifest("04-author", document_type="Notification")
        self.assert_error_code("cross_phase_mismatch")

    def test_cross_phase_binding_rejects_run_id_drift(self) -> None:
        self.make_successful_run()
        self.update_manifest("04-author", run_id="other-run")
        self.assert_error_code("cross_phase_mismatch")

    def test_design_phase_accepts_each_single_source(self) -> None:
        for source, agent in (("FIGMA", "prd-figma-reader"), ("STUDIO", "prd-studio-reader")):
            with self.subTest(source=source):
                self.make_successful_run()
                self.update_manifest("03-design", status="SUCCESS", design_source=source, agent=agent)
                self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_design_source_is_required_and_known(self) -> None:
        for value in (None, "BOTH", "FIGMA;STUDIO"):
            with self.subTest(value=value):
                self.make_successful_run()
                self.update_manifest("03-design", status="SUCCESS", design_source=value)
                self.assert_error_code("invalid_design_source")

    def test_design_source_must_match_status_and_reader(self) -> None:
        for changes in (
            {"status": "SKIPPED", "design_source": "STUDIO"},
            {"status": "SUCCESS", "design_source": "NONE"},
            {"status": "SUCCESS", "design_source": "STUDIO", "agent": "prd-figma-reader"},
            {"status": "SUCCESS", "design_source": "FIGMA", "agent": "prd-studio-reader"},
        ):
            with self.subTest(changes=changes):
                self.make_successful_run()
                self.update_manifest("03-design", **changes)
                self.assert_error_code("design_source_mismatch")

    def test_successful_summary_records_design_drift(self) -> None:
        for value in ("NOT_APPLICABLE", "NOT_CHECKED", "CURRENT", "REVIEW_NEEDED"):
            with self.subTest(value=value):
                self.make_successful_run(mode="UPDATE")
                self.update_manifest("07-summary", design_drift=value)
                self.assertEqual(validator.validate_run(self.run_dir), [])
        for value in (None, "STALE?"):
            with self.subTest(value=value):
                self.make_successful_run(mode="UPDATE")
                self.update_manifest("07-summary", design_drift=value)
                self.assert_error_code("invalid_design_drift")

    def test_skipped_figma_without_content_is_rejected(self) -> None:
        self.make_successful_run()
        (self.run_dir / "03-design" / "content.md").unlink()
        self.assert_error_code("missing_content")

    def test_skipped_figma_requires_nonempty_reason(self) -> None:
        self.make_successful_run()
        content = (self.run_dir / "03-design" / "content.md").read_text(encoding="utf-8")
        self.update_content("03-design", content.split("\n\n", 1)[0] + "\n\n")
        self.assert_error_code("missing_skipped_design_reason")

    def test_missing_base_phase_is_rejected(self) -> None:
        self.make_successful_run()
        (self.run_dir / "02-context").rename(self.run_dir / "02-context-removed")
        self.assert_error_code("invalid_phase_topology")

    def test_handoff_missing_field_is_rejected(self) -> None:
        self.make_successful_run()
        content = (self.run_dir / "01-plan" / "content.md").read_text(encoding="utf-8")
        self.update_content("01-plan", "\n".join(content.splitlines()[:11]))
        self.assert_error_code("missing_handoff_field")

    def test_handoff_manifest_mismatch_is_rejected(self) -> None:
        self.make_successful_run()
        content = (self.run_dir / "01-plan" / "content.md").read_text(encoding="utf-8")
        self.update_content("01-plan", content.replace("PHASE: PLAN", "PHASE: LOAD", 1))
        self.assert_error_code("handoff_mismatch")

    def test_artifact_dir_mismatch_is_rejected(self) -> None:
        self.make_successful_run()
        self.update_manifest("01-plan", artifact_dir="/tmp/other-run")
        self.assert_error_code("artifact_dir_mismatch")

    def test_run_inside_repository_is_rejected(self) -> None:
        self.make_successful_run()
        self.assert_error_code("run_dir_inside_repository", self.run_dir.parent)

    def test_cli_accepts_repository_root_flag(self) -> None:
        self.make_successful_run()
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            exit_code = validator.main([
                "run",
                "--run-dir",
                str(self.run_dir),
                "--repository-root",
                str(self.run_dir.parent),
            ])
        self.assertEqual(exit_code, 1)
        self.assertIn("ERROR run_dir_inside_repository", stream.getvalue())

    def test_duplicate_content_artifact_is_rejected(self) -> None:
        self.make_successful_run()
        self.update_manifest("01-plan", artifacts=[{"path": "content.md", "type": "content"}, {"path": "content.md", "type": "content"}])
        self.assert_error_code("invalid_content_artifact")

    def test_non_string_falsy_target_path_is_rejected(self) -> None:
        for value in (None, False, 0, [], {}):
            with self.subTest(value=value):
                self.make_successful_run()
                self.update_manifest("04-author", target_path=value)
                self.assert_error_code("invalid_target_path")
                self.run_dir = Path(self.temp_dir.name) / f"run-{len(list(Path(self.temp_dir.name).iterdir()))}"

    def test_empty_string_target_path_is_allowed_only_for_load(self) -> None:
        self.make_successful_run()
        self.update_manifest("00-load", target_path="")
        self.assertEqual(validator.validate_run(self.run_dir), [])

    def test_empty_string_target_path_is_rejected_from_plan_onward(self) -> None:
        phase_directories = (
            "01-plan",
            "02-context",
            "03-design",
            "04-author",
            "05-qa-attempt-1",
            "06-repair-skipped",
            "07-summary",
        )
        for directory in phase_directories:
            with self.subTest(directory=directory):
                self.make_successful_run()
                self.update_manifest(directory, target_path="")
                self.assert_error_code("missing_target_path")
                self.run_dir = Path(self.temp_dir.name) / f"run-empty-target-{directory}"

    def test_unknown_status_is_rejected(self) -> None:
        self.make_successful_run()
        self.update_manifest("04-author", status="UNKNOWN")
        self.assert_error_code("unknown_status")

    def test_manifest_schema_and_agent_names_are_canonical(self) -> None:
        cases = (
            ({"schema_version": "2.0"}, "invalid_schema_version"),
            ({"agent": "evil-agent"}, "unknown_agent"),
            ({"next_agent": "evil-agent"}, "unknown_next_agent"),
        )
        for index, (updates, code) in enumerate(cases):
            with self.subTest(updates=updates):
                self.make_successful_run()
                self.update_manifest("01-plan", **updates)
                self.assert_error_code(code)
                self.run_dir = Path(self.temp_dir.name) / f"run-canonical-{index}"

    def test_unknown_complexity_uses_zero_retry_limit(self) -> None:
        self.make_successful_run()
        self.assertEqual(validator.validate_run(self.run_dir), [])
        self.update_manifest("00-load", retry_limit=1)
        self.assert_error_code("invalid_retry_limit")

    def test_load_phase_requires_unknown_complexity_before_plan(self) -> None:
        self.make_successful_run()
        self.update_manifest("00-load", complexity="Simple", retry_limit=1)
        self.assert_error_code("invalid_load_complexity")

    def test_simple_complexity_uses_one_retry_limit(self) -> None:
        self.make_successful_run(complexity="Simple")
        self.assertEqual(validator.validate_run(self.run_dir), [])
        self.update_manifest("05-qa-attempt-1", retry_limit=2)
        self.assert_error_code("invalid_retry_limit")

    def test_complex_complexity_uses_two_retry_limit(self) -> None:
        self.make_successful_run(complexity="Complex")
        self.assertEqual(validator.validate_run(self.run_dir), [])
        self.update_manifest("05-qa-attempt-1", retry_limit=1)
        self.assert_error_code("invalid_retry_limit")

    def test_simple_retry_count_above_one_is_rejected(self) -> None:
        self.make_successful_run(complexity="Simple")
        self.update_manifest("05-qa-attempt-1", retry_count=2)
        self.assert_error_code("retry_count_exceeded")

    def test_complex_retry_count_above_two_is_rejected(self) -> None:
        self.make_successful_run(complexity="Complex")
        self.update_manifest("05-qa-attempt-1", retry_count=3)
        self.assert_error_code("retry_count_exceeded")

    def test_two_consolidation_attempts_are_rejected(self) -> None:
        self.make_successful_run()
        self.update_manifest("07-summary", consolidation_attempts=2)
        self.assert_error_code("consolidation_attempts_exceeded")

    def test_negative_and_boolean_retry_values_are_rejected(self) -> None:
        expected_codes = {
            "retry_count": "invalid_retry_count",
            "retry_limit": "invalid_retry_limit",
            "consolidation_attempts": "invalid_consolidation_attempts",
        }
        for field in ("retry_count", "retry_limit", "consolidation_attempts"):
            for value in (-1, True):
                with self.subTest(field=field, value=value):
                    self.make_successful_run()
                    self.update_manifest("01-plan", **{field: value})
                    self.assert_error_code(expected_codes[field])
                    self.run_dir = Path(self.temp_dir.name) / f"run-invalid-{field}-{value}"

    def test_document_not_found_blocked_summary_rejects_clean_qa(self) -> None:
        self.assert_clean_qa_rejects_terminal_failure("DOCUMENT_NOT_FOUND")

    def test_terminal_success_requires_checklist_passed(self) -> None:
        self.make_successful_run()
        self.update_manifest("07-summary", qa_verdict="CHECKLIST_FAILED")
        self.assert_error_code("terminal_success_without_checklist")

    def test_missing_summary_is_rejected(self) -> None:
        self.make_successful_run()
        for path in (self.run_dir / "07-summary").iterdir():
            path.unlink()
        (self.run_dir / "07-summary").rmdir()
        self.assert_error_code("missing_summary")

    def test_missing_summary_does_not_suppress_topology_diagnostics(self) -> None:
        self.make_successful_run()
        self.update_manifest("02-context", status="BLOCKED", error_code="ROLES_FILE_NOT_FOUND")
        for path in (self.run_dir / "06-repair-skipped").iterdir():
            path.unlink()
        (self.run_dir / "06-repair-skipped").rmdir()
        for path in (self.run_dir / "07-summary").iterdir():
            path.unlink()
        (self.run_dir / "07-summary").rmdir()
        codes = {error.code for error in validator.validate_run(self.run_dir)}
        self.assertIn("missing_summary", codes)
        self.assertIn("invalid_terminal_topology", codes)
        self.assertIn("invalid_phase_topology", codes)

    def test_unresolved_template_token_is_rejected(self) -> None:
        self.make_successful_run()
        self.update_manifest("01-plan", error_details="TODO: fill target")
        self.assert_error_code("unresolved_template")

    def assert_clean_qa_rejects_terminal_failure(self, error_code: str, status: str = "BLOCKED") -> None:
        self.make_successful_run()
        self.update_manifest("07-summary", status=status, error_code=error_code, error_details="fixture terminal state")
        self.assert_error_code("invalid_success_terminal_topology")

    def test_missing_roles_file_blocked_summary_rejects_clean_qa(self) -> None:
        self.assert_clean_qa_rejects_terminal_failure("ROLES_FILE_NOT_FOUND")

    def test_unresolved_roles_blocked_summary_rejects_clean_qa(self) -> None:
        self.assert_clean_qa_rejects_terminal_failure("RISK_ITEMS_FOUND")

    def test_qa_retry_exhausted_run_requires_failed_final_qa_topology(self) -> None:
        self.make_exhausted_run("Simple")
        self.assertEqual(validator.validate_run(self.run_dir), [])
        self.update_manifest("05-qa-attempt-2", status="SUCCESS", error_code="NONE", qa_verdict="CHECKLIST_PASSED")
        self.assert_error_code("invalid_failed_terminal_topology")

    def test_consolidation_regression_run_requires_failed_final_qa_topology(self) -> None:
        self.make_successful_run(qa_attempts=2)
        self.update_manifest("05-qa-attempt-1", retry_count=0)
        self.update_manifest("06-repair-skipped", consolidation_attempts=1)
        self.update_manifest("05-qa-attempt-2", status="SUCCESS", error_code="CHECKLIST_FAILED", qa_verdict="CHECKLIST_FAILED", next_agent="prd-author", retry_count=0)
        self.write_phase(self.run_dir, "06-consolidation-attempt-1", phase="REPAIR", status="SUCCESS", consolidation_attempts=1, qa_verdict="CHECKLIST_PASSED")
        self.update_manifest("07-summary", status="FAILED", error_code="CONSOLIDATION_REGRESSION", qa_verdict="CHECKLIST_FAILED")
        self.assertEqual(validator.validate_run(self.run_dir), [])
        self.update_manifest("05-qa-attempt-2", status="SUCCESS", error_code="NONE", qa_verdict="CHECKLIST_PASSED")
        self.assert_error_code("invalid_failed_terminal_topology")

    def test_terminal_summary_status_is_pinned_to_terminal_values(self) -> None:
        for status in ("SUCCESS_WITH_WARNINGS", "SKIPPED", "UNKNOWN"):
            with self.subTest(status=status):
                self.make_exhausted_run("Simple")
                self.update_manifest("07-summary", status=status)
                self.assert_error_code("invalid_terminal_summary_status")
                self.run_dir = Path(self.temp_dir.name) / f"run-terminal-status-{status}"

    def test_summary_qa_verdict_must_equal_final_qa_verdict(self) -> None:
        self.make_exhausted_run("Simple")
        self.update_manifest("07-summary", qa_verdict="CHECKLIST_PASSED")
        self.assert_error_code("invalid_summary_qa_verdict")

    def test_failed_final_qa_rejects_unrelated_terminal_error_code(self) -> None:
        self.make_exhausted_run("Simple")
        self.update_manifest("07-summary", error_code="AUTHOR_WRITE_FAILURE")
        self.assert_error_code("invalid_failed_terminal_topology")


if __name__ == "__main__":
    unittest.main()
