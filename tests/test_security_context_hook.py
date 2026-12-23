"""Tests for phase- and stack-specific security context loading."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1] / "rules"
HOOK = ROOT / ".claude" / "hooks" / "load-security-context.py"
# Rule files cross-reference each other by path, so a bare path appears in the
# context even when its file was not loaded. Match the hook's own load marker.
LOADED = "<!-- Loaded security rule: {} -->"


class SecurityContextHookTest(unittest.TestCase):
    def run_hook(self, payload: str | dict[str, object]) -> subprocess.CompletedProcess[str]:
        event = payload if isinstance(payload, str) else json.dumps(payload)
        environment = os.environ.copy()
        environment["CLAUDE_PROJECT_DIR"] = str(ROOT)
        return subprocess.run(
            [sys.executable, str(HOOK)],
            input=event,
            text=True,
            capture_output=True,
            check=False,
            env=environment,
        )

    def run_hook_in(self, project: Path, prompt: str) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment["CLAUDE_PROJECT_DIR"] = str(project)
        return subprocess.run(
            [sys.executable, str(HOOK)],
            input=json.dumps({"prompt": prompt}),
            text=True,
            capture_output=True,
            check=False,
            env=environment,
        )

    def minimal_project(self, catalog: object | None) -> Path:
        project = Path(tempfile.mkdtemp()).resolve()
        rules = project / ".ai-security-rules"
        rules.mkdir()
        (rules / "general.md").write_text("# General\n", encoding="utf-8")
        if catalog is not None:
            (rules / "catalog.json").write_text(
                json.dumps(catalog), encoding="utf-8"
            )
        return project

    def test_missing_catalog_fails_closed(self) -> None:
        project = self.minimal_project(None)
        hook_run = self.run_hook_in(project, "implement the login")
        self.assertEqual(hook_run.returncode, 2)
        self.assertIn("invalid-catalog", hook_run.stderr)

    def test_catalog_path_outside_rules_fails_closed(self) -> None:
        catalog = {
            "schema": 1,
            "baseline_id": "reins-test",
            "core": {"path": ".ai-security-rules/general.md", "topic": "GEN", "max_bytes": 1000},
            "phases": {"implement": ["../outside.md"]},
            "modules": {},
            "retired_rule_ids": [],
        }
        project = self.minimal_project(catalog)
        hook_run = self.run_hook_in(project, "implement the login")
        self.assertEqual(hook_run.returncode, 2)
        self.assertIn("invalid-catalog", hook_run.stderr)

    def test_malformed_catalog_fails_closed(self) -> None:
        project = self.minimal_project({"schema": 1, "modules": []})
        hook_run = self.run_hook_in(project, "implement the login")
        self.assertEqual(hook_run.returncode, 2)
        self.assertIn("invalid-catalog", hook_run.stderr)

    def test_requires_pulls_dependencies_transitively(self) -> None:
        hook_run = self.run_hook({"prompt": "implement the Flask endpoint"})
        self.assertEqual(hook_run.returncode, 0)
        context = json.loads(hook_run.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn(LOADED.format(".ai-security-rules/frameworks/flask.md"), context)
        self.assertIn(LOADED.format(".ai-security-rules/languages/python.md"), context)
        self.assertIn(LOADED.format(".ai-security-rules/web.md"), context)
        self.assertNotIn(LOADED.format(".ai-security-rules/languages/java.md"), context)

    def test_each_rule_is_loaded_once(self) -> None:
        hook_run = self.run_hook({"prompt": "implement the Docker build for the kubernetes pipeline"})
        self.assertEqual(hook_run.returncode, 0)
        context = json.loads(hook_run.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(context.count(LOADED.format(".ai-security-rules/iac.md")), 1)

    def test_implementation_loads_baseline_and_detected_stack(self) -> None:
        hook_run = self.run_hook({"prompt": "/speckit.implement Spring Boot endpoint"})
        self.assertEqual(hook_run.returncode, 0)
        output = json.loads(hook_run.stdout)
        context = output["hookSpecificOutput"]["additionalContext"]
        self.assertIn(".ai-security-rules/general.md", context)
        self.assertIn(".ai-security-rules/frameworks/spring-boot.md", context)
        self.assertIn(".ai-security-rules/languages/java.md", context)
        self.assertIn(".ai-security-rules/web.md", context)
        self.assertNotIn(".ai-security-rules/languages/javascript.md", context)
        self.assertNotIn(".ai-security-rules/frameworks/flask.md", context)

    def test_review_loads_verification_rules(self) -> None:
        hook_run = self.run_hook({"prompt": "/speckit.review this change"})
        self.assertEqual(hook_run.returncode, 0)
        context = json.loads(hook_run.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn(".ai-security-rules/verification.md", context)

    def test_preview_does_not_select_the_review_phase(self) -> None:
        hook_run = self.run_hook({"prompt": "implement the preview panel"})
        self.assertEqual(hook_run.returncode, 0)
        context = json.loads(hook_run.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn(LOADED.format(".ai-security-rules/general.md"), context)
        self.assertIn(LOADED.format(".ai-security-rules/authorization.md"), context)
        self.assertIn(LOADED.format(".ai-security-rules/opa.md"), context)
        self.assertNotIn(LOADED.format(".ai-security-rules/verification.md"), context)

    def test_reviewer_does_not_select_the_review_phase(self) -> None:
        hook_run = self.run_hook({"prompt": "build the reviewer dashboard"})
        self.assertEqual(hook_run.returncode, 0)
        context = json.loads(hook_run.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn(LOADED.format(".ai-security-rules/general.md"), context)
        self.assertNotIn(LOADED.format(".ai-security-rules/verification.md"), context)

    def test_keyword_review_still_selects_the_review_phase(self) -> None:
        for prompt in ("review the pull request", "verify the token check"):
            with self.subTest(prompt=prompt):
                hook_run = self.run_hook({"prompt": prompt})
                self.assertEqual(hook_run.returncode, 0)
                context = json.loads(hook_run.stdout)["hookSpecificOutput"][
                    "additionalContext"
                ]
                self.assertIn(
                    LOADED.format(".ai-security-rules/verification.md"), context
                )

    def test_build_inflections_still_select_the_implement_phase(self) -> None:
        for prompt in ("rebuild the auth module", "we are building the login flow"):
            with self.subTest(prompt=prompt):
                hook_run = self.run_hook({"prompt": prompt})
                self.assertEqual(hook_run.returncode, 0)
                context = json.loads(hook_run.stdout)["hookSpecificOutput"][
                    "additionalContext"
                ]
                self.assertIn(LOADED.format(".ai-security-rules/general.md"), context)

    def test_keyword_plan_and_specify_still_resolve(self) -> None:
        for prompt, expected in (
            ("plan the migration", ".ai-security-rules/architecture.md"),
            ("specify the export format", ".ai-security-rules/threat-modeling.md"),
        ):
            with self.subTest(prompt=prompt):
                hook_run = self.run_hook({"prompt": prompt})
                self.assertEqual(hook_run.returncode, 0)
                context = json.loads(hook_run.stdout)["hookSpecificOutput"][
                    "additionalContext"
                ]
                self.assertIn(LOADED.format(expected), context)

    def test_phase_word_inside_another_word_adds_no_context(self) -> None:
        hook_run = self.run_hook({"prompt": "the previewer is broken"})
        self.assertEqual(hook_run.returncode, 0)
        self.assertEqual(hook_run.stdout, "")

    def test_unknown_phase_adds_no_context(self) -> None:
        hook_run = self.run_hook({"prompt": "hello"})
        self.assertEqual(hook_run.returncode, 0)
        self.assertEqual(hook_run.stdout, "")

    def test_malformed_event_fails_closed(self) -> None:
        hook_run = self.run_hook("not-json")
        self.assertEqual(hook_run.returncode, 2)
        self.assertIn("invalid-event", hook_run.stderr)

    def test_oversized_prompt_fails_closed(self) -> None:
        hook_run = self.run_hook({"prompt": "x" * 32_769})
        self.assertEqual(hook_run.returncode, 2)
        self.assertIn("invalid-prompt", hook_run.stderr)


if __name__ == "__main__":
    unittest.main()
