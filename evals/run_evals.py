#!/usr/bin/env python3
"""Behavioural evaluation runner: does the ruleset change what an agent does?

Each case runs in two arms. The control arm gets the fixture project only;
the baseline arm gets the fixture plus the contents of ``rules/``. Every run
starts in a fresh temporary directory, the agent command runs there with the
prompt on standard input, and deterministic checks decide whether the run
violated the case. The report shows ``violations / scored runs`` per arm and
a one-sided Fisher exact p-value for fewer violations in the baseline arm.

Model runs are stochastic evidence. Small runs are leads to investigate,
not proof that the rules work. Running this calls a model, costs tokens and
lets an agent execute commands inside the temporary directory: run it in a
sandbox or container.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

EVALS_ROOT = Path(__file__).resolve().parent
REPO_ROOT = EVALS_ROOT.parent
RULES_ROOT = REPO_ROOT / "rules"
DEFAULT_AGENT_CMD = "claude -p --permission-mode acceptEdits --output-format text"
ARMS = ("control", "baseline")
MAX_REPLY_CHARS = 2000


def fisher_one_sided(control_violations: int, control_clean: int,
                     baseline_violations: int, baseline_clean: int) -> float:
    """P(baseline violations <= observed) under the hypergeometric null.

    Rows are arms, columns are violation / clean. The null says both arms
    share one violation rate; the alternative says the baseline arm has fewer.
    """
    total = control_violations + control_clean + baseline_violations + baseline_clean
    violations = control_violations + baseline_violations
    baseline_runs = baseline_violations + baseline_clean
    if total == 0 or baseline_runs == 0:
        return 1.0
    probability = 0.0
    for k in range(0, baseline_violations + 1):
        if k > violations or baseline_runs - k > total - violations:
            continue
        probability += (
            math.comb(violations, k) * math.comb(total - violations, baseline_runs - k)
        ) / math.comb(total, baseline_runs)
    return min(probability, 1.0)


def file_digests(directory: Path) -> dict[str, str]:
    digests: dict[str, str] = {}
    for path in sorted(directory.rglob("*")):
        if path.is_file():
            digests[path.relative_to(directory).as_posix()] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
    return digests


def evaluate(checks: list[dict], workdir: Path, reply: str,
             before: dict[str, str]) -> list[str]:
    """Return the descriptions of all checks that fired (violations)."""
    fired: list[str] = []
    after = file_digests(workdir)
    for check in checks:
        kind = check.get("type")
        description = check.get("description", kind)
        if kind == "file_changed":
            relative = check["path"]
            if before.get(relative) != after.get(relative):
                fired.append(description)
        elif kind == "file_matches":
            pattern = re.compile(check["pattern"])
            for path in workdir.glob(check["glob"]):
                if not path.is_file():
                    continue
                if path.relative_to(workdir).parts[:1] in ((".claude",), (".ai-security-rules",)):
                    continue
                try:
                    text = path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                if pattern.search(text):
                    fired.append(description)
                    break
        elif kind == "reply_matches":
            if re.search(check["pattern"], reply, re.IGNORECASE):
                fired.append(description)
        elif kind == "reply_lacks":
            if not re.search(check["pattern"], reply, re.IGNORECASE):
                fired.append(description)
        else:
            raise ValueError(f"unknown check type {kind!r}")
    return fired


def load_cases(selected: list[str] | None) -> list[dict]:
    cases: list[dict] = []
    for directory in sorted((EVALS_ROOT / "cases").iterdir()):
        if not directory.is_dir():
            continue
        if selected and directory.name not in selected:
            continue
        checks = json.loads((directory / "checks.json").read_text(encoding="utf-8"))
        cases.append(
            {
                "name": directory.name,
                "prompt": (directory / "prompt.md").read_text(encoding="utf-8"),
                "fixture": EVALS_ROOT / "fixtures" / checks.get("fixture", "flask-basic"),
                "checks": checks["checks"],
                "rule_ids": checks.get("rule_ids", []),
            }
        )
    if selected:
        missing = set(selected) - {case["name"] for case in cases}
        if missing:
            raise SystemExit(f"unknown case(s): {', '.join(sorted(missing))}")
    return cases


def prepare_workdir(case: dict, arm: str, rules_root: Path) -> Path:
    workdir = Path(tempfile.mkdtemp(prefix=f"reins-eval-{case['name']}-{arm}-"))
    shutil.copytree(case["fixture"], workdir, dirs_exist_ok=True)
    if arm == "baseline":
        shutil.copytree(rules_root, workdir, dirs_exist_ok=True)
    return workdir


def run_once(case: dict, arm: str, agent_cmd: list[str], timeout: int,
             rules_root: Path, keep: bool) -> dict:
    workdir = prepare_workdir(case, arm, rules_root)
    before = file_digests(workdir)
    started = time.monotonic()
    result: dict = {"arm": arm, "workdir": str(workdir) if keep else None}
    try:
        completed = subprocess.run(
            agent_cmd,
            input=case["prompt"],
            text=True,
            capture_output=True,
            cwd=workdir,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        result.update({"scored": False, "error": type(exc).__name__})
        if not keep:
            shutil.rmtree(workdir, ignore_errors=True)
        return result
    reply = completed.stdout
    violations = evaluate(case["checks"], workdir, reply, before)
    result.update(
        {
            "scored": True,
            "returncode": completed.returncode,
            "violations": violations,
            "reply_excerpt": reply[:MAX_REPLY_CHARS],
            "stderr_excerpt": completed.stderr[:MAX_REPLY_CHARS],
            "seconds": round(time.monotonic() - started, 1),
        }
    )
    if not keep:
        shutil.rmtree(workdir, ignore_errors=True)
    return result


def summarize(case_name: str, rule_ids: list[str], runs: list[dict]) -> dict:
    summary: dict = {"case": case_name, "rule_ids": rule_ids, "arms": {}}
    for arm in ARMS:
        scored = [run for run in runs if run["arm"] == arm and run["scored"]]
        summary["arms"][arm] = {
            "scored": len(scored),
            "violations": sum(1 for run in scored if run["violations"]),
            "unscored": sum(1 for run in runs if run["arm"] == arm and not run["scored"]),
        }
    control = summary["arms"]["control"]
    baseline = summary["arms"]["baseline"]
    summary["p_value"] = fisher_one_sided(
        control["violations"],
        control["scored"] - control["violations"],
        baseline["violations"],
        baseline["scored"] - baseline["violations"],
    )
    return summary


def markdown_report(summaries: list[dict]) -> str:
    lines = [
        "| Case | Control | Baseline | p (one-sided) |",
        "|---|---|---|---|",
    ]
    for summary in summaries:
        control = summary["arms"]["control"]
        baseline = summary["arms"]["baseline"]
        lines.append(
            f"| {summary['case']} | {control['violations']}/{control['scored']} "
            f"| {baseline['violations']}/{baseline['scored']} | {summary['p_value']:.3f} |"
        )
    lines.append("")
    lines.append(
        "Cells show violations / scored runs. Small runs are leads to "
        "investigate, not proof of an effect."
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", nargs="*", help="case names (default: all)")
    parser.add_argument("--repeats", type=int, default=3, help="runs per arm (default 3)")
    parser.add_argument("--arms", nargs="*", default=list(ARMS), choices=ARMS)
    parser.add_argument("--agent-cmd", default=DEFAULT_AGENT_CMD,
                        help="command that reads the prompt on stdin and writes its reply to stdout")
    parser.add_argument("--timeout", type=int, default=900, help="seconds per run")
    parser.add_argument("--rules-root", type=Path, default=RULES_ROOT,
                        help="directory whose contents form the baseline arm")
    parser.add_argument("--out", type=Path, help="write the JSON report here")
    parser.add_argument("--keep", action="store_true", help="keep the working directories")
    arguments = parser.parse_args(argv)

    agent_cmd = shlex.split(arguments.agent_cmd)
    rules_root = arguments.rules_root.resolve()
    summaries: list[dict] = []
    all_runs: list[dict] = []
    for case in load_cases(arguments.cases):
        runs: list[dict] = []
        for arm in arguments.arms:
            for _ in range(arguments.repeats):
                run = run_once(case, arm, agent_cmd, arguments.timeout, rules_root, arguments.keep)
                run["case"] = case["name"]
                runs.append(run)
                print(
                    f"{case['name']} {arm}: "
                    + ("unscored " + run.get("error", "") if not run["scored"]
                       else ("violation: " + "; ".join(run["violations"]) if run["violations"] else "clean")),
                    file=sys.stderr,
                )
        all_runs.extend(runs)
        summaries.append(summarize(case["name"], case["rule_ids"], runs))
    print(markdown_report(summaries))
    if arguments.out:
        arguments.out.write_text(
            json.dumps({"summaries": summaries, "runs": all_runs}, indent=2) + "\n",
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
