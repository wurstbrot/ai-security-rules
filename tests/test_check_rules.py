"""Tests for the structural ruleset check."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import check_rules  # noqa: E402


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class CheckRulesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name).resolve()
        self.rules = self.root / "rules"
        self.catalog = {
            "schema": 1,
            "baseline_id": "reins-1.0.0",
            "core": {"path": ".ai-security-rules/general.md", "topic": "GEN", "max_bytes": 4096},
            "phases": {"implement": [".ai-security-rules/general.md"]},
            "modules": {
                ".ai-security-rules/web.md": {
                    "topic": "WEB",
                    "applies_when": "HTTP",
                    "triggers": ["http"],
                    "requires": [],
                }
            },
            "retired_rule_ids": [],
        }
        self.write_catalog()
        write(self.rules / "AGENTS.md", "Baseline-id: reins-1.0.0\nRead `web.md`.\n")
        write(self.rules / "CLAUDE.md", "See @AGENTS.md\n")
        write(
            self.rules / ".ai-security-rules" / "general.md",
            "# General\nBaseline-id: reins-1.0.0\n\n- [reins-GEN-001] Validate input.\n"
            "- [reins-GEN-002] See `.ai-security-rules/web.md`.\n\n# Sources\n- src\n",
        )
        write(
            self.rules / ".ai-security-rules" / "web.md",
            "# Web\n\n- [reins-WEB-001] Set headers.\n\n```\n- not a rule\n```\n\n# Sources\n- src\n",
        )
        write(
            self.root / "evals" / "cases" / "case-a" / "checks.json",
            json.dumps({"rule_ids": ["reins-WEB-001"], "checks": []}),
        )

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def write_catalog(self) -> None:
        write(self.rules / ".ai-security-rules" / "catalog.json", json.dumps(self.catalog))

    def test_consistent_fixture_has_no_problems(self) -> None:
        self.assertEqual(check_rules.problems(self.root), [])

    def test_duplicate_identifier(self) -> None:
        write(
            self.rules / ".ai-security-rules" / "web.md",
            "# Web\n\n- [reins-WEB-001] a.\n- [reins-WEB-001] b.\n\n# Sources\n",
        )
        self.assertTrue(any("already used" in p for p in check_rules.problems(self.root)))

    def test_retired_identifier(self) -> None:
        self.catalog["retired_rule_ids"] = ["reins-WEB-001"]
        self.write_catalog()
        self.assertTrue(any("is retired" in p for p in check_rules.problems(self.root)))

    def test_wrong_topic(self) -> None:
        write(self.rules / ".ai-security-rules" / "web.md", "# Web\n\n- [reins-GEN-009] a.\n\n# Sources\n")
        self.assertTrue(any("uses topic GEN" in p for p in check_rules.problems(self.root)))

    def test_bullet_without_identifier(self) -> None:
        write(self.rules / ".ai-security-rules" / "web.md", "# Web\n\n- Set headers.\n\n# Sources\n")
        self.assertTrue(any("without identifier" in p for p in check_rules.problems(self.root)))

    def test_file_missing_from_catalog(self) -> None:
        write(self.rules / ".ai-security-rules" / "extra.md", "# Extra\n\n# Sources\n")
        self.assertTrue(any("not listed" in p for p in check_rules.problems(self.root)))

    def test_catalog_path_without_file(self) -> None:
        self.catalog["modules"][".ai-security-rules/missing.md"] = {
            "topic": "MISS", "applies_when": "", "triggers": [], "requires": []
        }
        self.write_catalog()
        write(self.rules / "AGENTS.md", "Baseline-id: reins-1.0.0\n`web.md` `missing.md`\n")
        self.assertTrue(any("does not exist" in p for p in check_rules.problems(self.root)))

    def test_dangling_reference(self) -> None:
        write(
            self.rules / ".ai-security-rules" / "web.md",
            "# Web\n\n- [reins-WEB-001] See `.ai-security-rules/nope.md`.\n\n# Sources\n",
        )
        self.assertTrue(any("missing file" in p for p in check_rules.problems(self.root)))

    def test_module_not_in_agents(self) -> None:
        write(self.rules / "AGENTS.md", "Baseline-id: reins-1.0.0\n")
        self.assertTrue(any("not mentioned" in p for p in check_rules.problems(self.root)))

    def test_baseline_id_mismatch(self) -> None:
        write(self.rules / "AGENTS.md", "Baseline-id: reins-0.9.0\nRead `web.md`.\n")
        self.assertTrue(any("differs from catalog" in p for p in check_rules.problems(self.root)))

    def test_missing_sources_section(self) -> None:
        write(self.rules / ".ai-security-rules" / "web.md", "# Web\n\n- [reins-WEB-001] a.\n")
        self.assertTrue(any("no '# Sources'" in p for p in check_rules.problems(self.root)))

    def test_core_over_budget(self) -> None:
        self.catalog["core"]["max_bytes"] = 10
        self.write_catalog()
        self.assertTrue(any("budget" in p for p in check_rules.problems(self.root)))

    def test_eval_case_with_unknown_identifier(self) -> None:
        write(
            self.root / "evals" / "cases" / "case-a" / "checks.json",
            json.dumps({"rule_ids": ["reins-WEB-999"], "checks": []}),
        )
        self.assertTrue(any("unknown rule id" in p for p in check_rules.problems(self.root)))

    def test_main_exit_codes(self) -> None:
        self.assertEqual(check_rules.main(["--root", str(self.root)]), 0)
        write(self.rules / "AGENTS.md", "Baseline-id: reins-1.0.0\n")
        self.assertEqual(check_rules.main(["--root", str(self.root)]), 1)


if __name__ == "__main__":
    unittest.main()
