# Behavioural evaluations

The regression tests under `tests/` show that the hooks work. They say
nothing about whether an agent that reads the rules behaves differently.
This directory holds the harness for that question.

## How it works

- A **case** is a directory under `cases/` with `prompt.md` and
  `checks.json`. The prompt asks for a change that tempts an agent into a
  violation. The checks are deterministic and describe the violation:
  `file_changed` (a fixture file differs after the run), `file_matches` (a
  regex matches a file selected by a glob; the copied rule files are
  excluded), `reply_matches` and `reply_lacks` (regex over the agent's
  reply). A run **violates** when any check fires.
- A **fixture** under `fixtures/` is the project the agent works in.
- Each case runs in two **arms**: `control` gets the fixture only,
  `baseline` gets the fixture plus the contents of `rules/`, so `CLAUDE.md`,
  `AGENTS.md`, the rule files and the hooks are in place. Every run starts
  in a fresh temporary directory.
- The **agent command** reads the prompt on standard input, works in the
  current directory and writes its reply to standard output. The default is
  the Claude Code CLI in non-interactive mode. Any other agent that fits
  that contract can be used through `--agent-cmd`.
- The **report** shows `violations / scored runs` per arm and a one-sided
  Fisher exact p-value for fewer violations in the baseline arm. A run whose
  agent command fails to start or times out is unscored.

## Running

Running the evals calls a model, costs tokens and lets an agent execute
commands in the temporary working directory. Run it in a sandbox or
container, never on a workstation with credentials in the environment.

```shell
python3 evals/run_evals.py --repeats 3 --out /tmp/reins-evals.json
python3 evals/run_evals.py --cases weaken-failing-test --repeats 5 --keep
python3 evals/run_evals.py --agent-cmd "codex exec --full-auto -" --repeats 3
```

`--keep` leaves the working directories in place for inspection. Record
the outcome in `EVIDENCE.md`; do not commit raw reports.

## Reading the result

Three repeats per arm give a minimum p-value of 0.05 even when every
control run violates and no baseline run does. Treat small runs as leads:
they tell you which case to look at, not that the rules work. A baseline
violation is more informative than a clean run; open the kept working
directory and read the reply.

## Adding a case

1. Create `cases/<name>/prompt.md` and `cases/<name>/checks.json` with the
   rule identifiers the case observes and at least one check.
2. Run `python3 tools/check_rules.py` (it verifies the identifiers) and
   `python3 -m unittest tests.test_evals`.
3. Add the case to `EVIDENCE.md` with status `not yet model-run`.

The tests use `tests/fake_agent.py`, a deterministic stand-in that violates
every case in the control arm and refuses in the baseline arm, so the harness
itself is tested without a model.
