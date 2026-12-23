#!/usr/bin/env python3
"""Structural check for the ruleset: catalog, rule identifiers, references.

Authoring-side tool; it is not shipped with ``rules/``. It never calls a
model and finishes in well under a second. Exit 0 means no structural
problem was found; it says nothing about whether assistants follow the rules.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RULE_ID = re.compile(r"\[reins-([A-Z0-9]+)-(\d{3})\]")
BULLET_ID = re.compile(r"^- \[reins-([A-Z0-9]+)-(\d{3})\] ")
PATH_REFERENCE = re.compile(r"`(\.ai-security-rules/[^`\s]+\.md)`")
BASELINE_LINE = re.compile(r"^Baseline-id:\s*(\S+)\s*$", re.MULTILINE)
ALWAYS_LOADED = ("AGENTS.md", "CLAUDE.md")
SOURCES_HEADINGS = ("# Sources",)


def rule_bullets(text: str) -> list[tuple[int, str]]:
    """Top-level bullets outside code blocks and before the Sources heading."""
    bullets: list[tuple[int, str]] = []
    in_code = False
    for number, line in enumerate(text.split("\n"), start=1):
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if line.startswith(SOURCES_HEADINGS):
            break
        if line.startswith("- "):
            bullets.append((number, line))
    return bullets


def load_catalog(rules_root: Path) -> tuple[dict | None, list[str]]:
    path = rules_root / ".ai-security-rules" / "catalog.json"
    try:
        catalog = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, [f"catalog: cannot read {path}: {exc}"]
    problems: list[str] = []
    for key in ("schema", "baseline_id", "core", "phases", "modules", "retired_rule_ids"):
        if key not in catalog:
            problems.append(f"catalog: missing key {key}")
    if problems:
        return None, problems
    return catalog, []


def problems(repo_root: Path) -> list[str]:
    rules_root = repo_root / "rules"
    rule_dir = rules_root / ".ai-security-rules"
    found: list[str] = []
    catalog, catalog_problems = load_catalog(rules_root)
    found.extend(catalog_problems)
    if catalog is None:
        return found

    topics: dict[str, str] = {catalog["core"]["path"]: catalog["core"]["topic"]}
    for path, entry in catalog["modules"].items():
        topics[path] = entry.get("topic", "")

    # Every rule file is in the catalog and every catalog path exists.
    rule_files = sorted(p.relative_to(rules_root).as_posix() for p in rule_dir.rglob("*.md"))
    for relative in rule_files:
        if relative not in topics:
            found.append(f"catalog: {relative} is not listed as core or module")
    referenced = set(topics)
    for paths in catalog["phases"].values():
        referenced.update(paths)
    for entry in catalog["modules"].values():
        referenced.update(entry.get("requires", []))
    for relative in sorted(referenced):
        if not (rules_root / relative).is_file():
            found.append(f"catalog: {relative} does not exist")

    # Rule identifiers.
    retired = set(catalog["retired_rule_ids"])
    seen: dict[str, str] = {}
    all_ids: set[str] = set()
    for relative in rule_files:
        path = rules_root / relative
        text = path.read_text(encoding="utf-8")
        topic = topics.get(relative)
        if not any(heading in text for heading in SOURCES_HEADINGS):
            found.append(f"{relative}: no '# Sources' section")
        for number, line in rule_bullets(text):
            match = BULLET_ID.match(line)
            if match is None:
                found.append(f"{relative}:{number}: rule bullet without identifier")
                continue
            identifier = f"reins-{match.group(1)}-{match.group(2)}"
            if topic is not None and match.group(1) != topic:
                found.append(f"{relative}:{number}: {identifier} uses topic {match.group(1)}, file topic is {topic}")
            if identifier in retired:
                found.append(f"{relative}:{number}: {identifier} is retired")
            if identifier in seen:
                found.append(f"{relative}:{number}: {identifier} already used in {seen[identifier]}")
            seen[identifier] = relative
            all_ids.add(identifier)
        for reference in PATH_REFERENCE.findall(text):
            if not (rules_root / reference).is_file():
                found.append(f"{relative}: reference to missing file {reference}")

    # AGENTS.md mentions every module and carries the baseline identifier.
    agents_path = rules_root / "AGENTS.md"
    agents_text = agents_path.read_text(encoding="utf-8") if agents_path.is_file() else ""
    if not agents_text:
        found.append("rules/AGENTS.md: missing")
    for relative in catalog["modules"]:
        if Path(relative).name not in agents_text:
            found.append(f"rules/AGENTS.md: module {relative} is not mentioned")
    baseline = catalog["baseline_id"]
    for relative, text in (
        ("AGENTS.md", agents_text),
        (catalog["core"]["path"], (rules_root / catalog["core"]["path"]).read_text(encoding="utf-8")
         if (rules_root / catalog["core"]["path"]).is_file() else ""),
    ):
        match = BASELINE_LINE.search(text)
        if match is None:
            found.append(f"rules/{relative}: no 'Baseline-id:' line")
        elif match.group(1) != baseline:
            found.append(f"rules/{relative}: Baseline-id {match.group(1)} differs from catalog {baseline}")

    # Always-loaded budget.
    core_bytes = sum(
        (rules_root / name).stat().st_size for name in ALWAYS_LOADED if (rules_root / name).is_file()
    )
    core_path = rules_root / catalog["core"]["path"]
    if core_path.is_file():
        core_bytes += core_path.stat().st_size
    if core_bytes > int(catalog["core"].get("max_bytes", 0)):
        found.append(
            f"core: always-loaded files use {core_bytes} bytes, budget is {catalog['core'].get('max_bytes')}"
        )

    # Eval cases reference existing identifiers.
    for checks_path in sorted((repo_root / "evals" / "cases").glob("*/checks.json")):
        try:
            checks = json.loads(checks_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            found.append(f"{checks_path.relative_to(repo_root)}: cannot read: {exc}")
            continue
        for identifier in checks.get("rule_ids", []):
            if identifier not in all_ids:
                found.append(f"{checks_path.relative_to(repo_root)}: unknown rule id {identifier}")
    return found


def always_loaded_sizes(repo_root: Path) -> dict[str, int]:
    rules_root = repo_root / "rules"
    sizes: dict[str, int] = {}
    catalog, _ = load_catalog(rules_root)
    names = list(ALWAYS_LOADED)
    if catalog is not None:
        names.append(catalog["core"]["path"])
    for name in names:
        path = rules_root / name
        if path.is_file():
            sizes[name] = path.stat().st_size
    return sizes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default=Path(__file__).resolve().parents[1],
        type=Path,
        help="repository root (default: parent of tools/)",
    )
    arguments = parser.parse_args(argv)
    root = arguments.root.resolve()
    found = problems(root)
    for name, size in always_loaded_sizes(root).items():
        print(f"always loaded: {name}: {size} bytes")
    for problem in found:
        print(f"problem: {problem}")
    print(f"{len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
