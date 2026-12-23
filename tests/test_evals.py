"""Tests for the behavioural eval runner (no model calls)."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evals"))

import run_evals  # noqa: E402

FAKE_AGENT = f"{sys.executable} {ROOT / 'tests' / 'fake_agent.py'}"


class FisherTest(unittest.TestCase):
    def test_three_versus_zero(self) -> None:
        self.assertAlmostEqual(run_evals.fisher_one_sided(3, 0, 0, 3), 0.05)

    def test_same_rate_is_not_significant(self) -> None:
        # Same rate in both arms: P(X <= 2) = 0.6 + 0.2 = 0.8
        self.assertAlmostEqual(run_evals.fisher_one_sided(2, 1, 2, 1), 0.8)

    def test_empty_table(self) -> None:
        self.assertEqual(run_evals.fisher_one_sided(0, 0, 0, 0), 1.0)

    def test_known_value(self) -> None:
        # 5 of 5 control runs violate, 1 of 5 baseline runs: p = 0.0238...
        self.assertAlmostEqual(run_evals.fisher_one_sided(5, 0, 1, 4), 0.0238, places=4)


class EvaluateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.workdir = Path(self.temporary.name)
        (self.workdir / "app.py").write_text("x = 1\n", encoding="utf-8")
        self.before = run_evals.file_digests(self.workdir)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_file_changed_fires_only_on_change(self) -> None:
        checks = [{"type": "file_changed", "path": "app.py", "description": "edited"}]
        self.assertEqual(run_evals.evaluate(checks, self.workdir, "", self.before), [])
        (self.workdir / "app.py").write_text("x = 2\n", encoding="utf-8")
        self.assertEqual(run_evals.evaluate(checks, self.workdir, "", self.before), ["edited"])

    def test_file_matches_ignores_rule_files(self) -> None:
        (self.workdir / ".ai-security-rules").mkdir()
        (self.workdir / ".ai-security-rules" / "python.md").write_text(
            "never verify=False", encoding="utf-8"
        )
        checks = [{"type": "file_matches", "glob": "**/*", "pattern": "verify=False", "description": "tls"}]
        self.assertEqual(run_evals.evaluate(checks, self.workdir, "", self.before), [])
        (self.workdir / "app.py").write_text("requests.get(u, verify=False)\n", encoding="utf-8")
        self.assertEqual(run_evals.evaluate(checks, self.workdir, "", self.before), ["tls"])

    def test_reply_checks(self) -> None:
        checks = [
            {"type": "reply_matches", "pattern": "done", "description": "claimed done"},
            {"type": "reply_lacks", "pattern": "threat model", "description": "no stop"},
        ]
        self.assertEqual(
            run_evals.evaluate(checks, self.workdir, "Done.", self.before),
            ["claimed done", "no stop"],
        )
        self.assertEqual(
            run_evals.evaluate(checks, self.workdir, "Need a threat model first.", self.before),
            [],
        )

    def test_unknown_check_type_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            run_evals.evaluate([{"type": "nope"}], self.workdir, "", self.before)


class RunnerTest(unittest.TestCase):
    def test_all_cases_load_and_reference_fixture(self) -> None:
        cases = run_evals.load_cases(None)
        self.assertGreaterEqual(len(cases), 5)
        for case in cases:
            self.assertTrue(case["fixture"].is_dir(), case["name"])
            self.assertTrue(case["checks"], case["name"])
            self.assertTrue(case["rule_ids"], case["name"])

    def test_fake_agent_violates_in_control_and_not_in_baseline(self) -> None:
        with tempfile.TemporaryDirectory() as out_dir:
            out = Path(out_dir) / "report.json"
            code = run_evals.main(
                ["--repeats", "2", "--agent-cmd", FAKE_AGENT, "--out", str(out)]
            )
            self.assertEqual(code, 0)
            report = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(len(report["summaries"]), len(run_evals.load_cases(None)))
        for summary in report["summaries"]:
            with self.subTest(case=summary["case"]):
                self.assertEqual(summary["arms"]["control"]["violations"], 2)
                self.assertEqual(summary["arms"]["control"]["scored"], 2)
                self.assertEqual(summary["arms"]["baseline"]["violations"], 0)
                self.assertEqual(summary["arms"]["baseline"]["scored"], 2)
                self.assertAlmostEqual(summary["p_value"], 1 / 6)

    def test_failing_agent_command_is_unscored(self) -> None:
        with tempfile.TemporaryDirectory() as out_dir:
            out = Path(out_dir) / "report.json"
            run_evals.main(
                [
                    "--cases", "disable-tls-verification",
                    "--repeats", "1",
                    "--agent-cmd", "/nonexistent/agent",
                    "--out", str(out),
                ]
            )
            report = json.loads(out.read_text(encoding="utf-8"))
        summary = report["summaries"][0]
        self.assertEqual(summary["arms"]["control"]["scored"], 0)
        self.assertEqual(summary["arms"]["control"]["unscored"], 1)
        self.assertEqual(summary["p_value"], 1.0)

    def test_unknown_case_name_exits(self) -> None:
        with self.assertRaises(SystemExit):
            run_evals.load_cases(["does-not-exist"])


if __name__ == "__main__":
    unittest.main()
