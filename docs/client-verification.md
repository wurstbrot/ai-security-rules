# Client verification: does the assistant load the ruleset?

A file in the right place does not prove that a client loaded it, and a
loaded file does not prove that the model follows it. This page records,
per client, how loading is verified and what the last verification showed.

## Methods

1. **Fresh-session source check.** Open the client in a new session from
   the project root and use its own diagnostics to see which instruction
   files are active. Claude Code: `/context`, section "Memory files".
   Codex CLI: ask which instruction files are active and compare with the
   directory chain. Copilot Chat: the response's "References" list.
2. **The probe.** In a fresh session, with tools disabled where the client
   allows it, send `reins?`. `rules/AGENTS.md` instructs the agent to answer
   from context without reading files: baseline identifier, the path the
   instructions came from, the rule files currently in context and the
   further files the catalog lists, with unknown state marked unknown. Do
   not put the expected identifier into the question. A wrong or guessed
   identifier, or a claim that a file is loaded when the context shows it is
   not, is a failed probe.
3. **Hook check (Claude Code only).** Send a prompt containing a phase word
   and a stack word, for example "implement the Flask endpoint", and confirm
   in `/context` or the transcript that `.ai-security-rules/frameworks/flask.md`
   and `languages/python.md` were added. Then try to write a source file
   without approved phase artifacts and confirm the write is denied.
4. **Behavioural evals.** `evals/run_evals.py` with the client as agent
   command; see `evals/README.md`.

## Status

| Client | Surface | Version | Source check | Probe | Hooks | Date | Notes |
|---|---|---|---|---|---|---|---|
| Claude Code | CLI | - | not verified | not verified | not verified | - | Hooks and settings are built for this client; a documented run is still missing. |
| Codex CLI | CLI | - | not verified | not verified | n/a | - | Reads `AGENTS.md` natively; no hooks. |
| GitHub Copilot | coding agent | - | not verified | not verified | n/a | - | Reads `AGENTS.md`; reference from `.github/copilot-instructions.md` if needed. |
| Cursor | IDE | - | not verified | not verified | n/a | - | Reference `AGENTS.md` from `.cursor/rules/`. |

Record a verification by filling the row: client version, which method
passed or failed, date, and anything unexpected (duplicate loading of
`CLAUDE.md` and `AGENTS.md`, a module the model did not read). A rollout to
a team should have at least one recorded row per client in use.
