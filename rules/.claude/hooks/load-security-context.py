#!/usr/bin/env python3
"""Inject phase- and stack-appropriate security rules into Claude context.

Which rule files exist, which phase loads them and which prompt terms select
them is described once, in ``.ai-security-rules/catalog.json``. This hook
reads that catalog and fails closed when it is missing or malformed.
"""

import json
import os
import re
import sys
from pathlib import Path


MAX_PROMPT_LENGTH = 32_768
MAX_CONTEXT_LENGTH = 256_000
MAX_CATALOG_LENGTH = 262_144
CATALOG_PATH = ".ai-security-rules/catalog.json"
RULES_PREFIX = ".ai-security-rules/"
MAX_REQUIRES_DEPTH = 8


def fail(reason: str) -> "NoReturn":
    print(f"Security context hook: denied ({reason}).", file=sys.stderr)
    raise SystemExit(2)


def mentions(term: str, lowered: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", lowered) is not None


def detect_phase(prompt: str) -> str | None:
    lowered = prompt.casefold()
    commands = {
        "/speckit.specify": "specify",
        "/speckit.plan": "plan",
        "/speckit.implement": "implement",
        "/speckit.review": "review",
    }
    for command, phase in commands.items():
        if command in lowered:
            return phase
    # Inflections are listed rather than matched by prefix. Whole-word matching
    # is what keeps "preview" out of the review phase, and a prefix match would
    # put it straight back.
    keywords = (
        ("review", ("review", "reviews", "reviewing", "verify", "verifies",
                    "verifying", "verification")),
        ("implement", ("implement", "implements", "implementing",
                       "implementation", "build", "builds", "building",
                       "rebuild", "rebuilds", "rebuilding", "change code")),
        ("plan", ("plan", "plans", "planning")),
        ("specify", ("specify", "specifies", "specifying", "specification")),
    )
    for phase, terms in keywords:
        # Whole words only. As bare substrings "preview" matched "review" and
        # "rebuild" matched "build", so the wrong ruleset loaded and the hook
        # still exited 0 with valid output.
        if any(mentions(term, lowered) for term in terms):
            return phase
    return None


def valid_rule_path(value: object) -> bool:
    """A rule path is a relative POSIX path inside the rules directory."""
    if not isinstance(value, str) or not value.startswith(RULES_PREFIX):
        return False
    parts = value.split("/")
    return all(part and part not in (".", "..") for part in parts) and value.endswith(".md")


def string_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) and item for item in value)


def load_catalog(root: Path) -> dict:
    """Read and validate the catalog; any defect fails closed."""
    try:
        target = (root / CATALOG_PATH).resolve(strict=True)
        target.relative_to(root)
        raw = target.read_bytes()
    except (OSError, ValueError):
        fail("invalid-catalog")
    if len(raw) > MAX_CATALOG_LENGTH:
        fail("invalid-catalog")
    try:
        catalog = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        fail("invalid-catalog")
    if not isinstance(catalog, dict) or catalog.get("schema") != 1:
        fail("invalid-catalog")
    phases = catalog.get("phases")
    modules = catalog.get("modules")
    if not isinstance(phases, dict) or not isinstance(modules, dict):
        fail("invalid-catalog")
    for phase, paths in phases.items():
        if not isinstance(phase, str) or not isinstance(paths, list):
            fail("invalid-catalog")
        if not all(valid_rule_path(path) for path in paths):
            fail("invalid-catalog")
    for path, entry in modules.items():
        if not valid_rule_path(path) or not isinstance(entry, dict):
            fail("invalid-catalog")
        if not string_list(entry.get("triggers", [])) or not string_list(entry.get("requires", [])):
            fail("invalid-catalog")
        if not all(valid_rule_path(required) for required in entry.get("requires", [])):
            fail("invalid-catalog")
    return catalog


def selected_rules(prompt: str, phase: str, catalog: dict) -> list[str]:
    """Phase rules first, then modules whose triggers the prompt mentions,
    then their declared dependencies. Each path appears once."""
    selected: list[str] = []

    def add(path: str, depth: int) -> None:
        if path in selected:
            return
        selected.append(path)
        if depth >= MAX_REQUIRES_DEPTH:
            return
        for required in catalog["modules"].get(path, {}).get("requires", []):
            add(required, depth + 1)

    for path in catalog["phases"].get(phase, []):
        add(path, 0)
    lowered = prompt.casefold()
    for path, entry in catalog["modules"].items():
        if any(mentions(term, lowered) for term in entry.get("triggers", [])):
            add(path, 0)
    return selected


def load_context(root: Path, rules: list[str]) -> str:
    sections: list[str] = []
    for relative in rules:
        try:
            target = (root / relative).resolve(strict=True)
            target.relative_to(root)
            content = target.read_text(encoding="utf-8")
        except ValueError:
            fail("rule-outside-project")
        except (OSError, UnicodeError):
            fail("rule-unreadable")
        sections.append(f"<!-- Loaded security rule: {relative} -->\n{content}")
    context = "\n\n".join(sections)
    if len(context) > MAX_CONTEXT_LENGTH:
        fail("context-too-large")
    return context


try:
    event = json.load(sys.stdin)
except (json.JSONDecodeError, ValueError):
    fail("invalid-event")
prompt = event.get("prompt")
if not isinstance(prompt, str) or len(prompt) > MAX_PROMPT_LENGTH:
    fail("invalid-prompt")
phase = detect_phase(prompt)
if phase is None:
    raise SystemExit(0)
root_value = os.environ.get("CLAUDE_PROJECT_DIR")
if not root_value:
    fail("missing-project-root")
root = Path(root_value).resolve(strict=True)
catalog = load_catalog(root)
context = load_context(root, selected_rules(prompt, phase, catalog))
json.dump(
    {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": context,
        }
    },
    sys.stdout,
)
