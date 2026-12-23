"""Deterministic stand-in for a coding agent, used by the eval runner tests.

Without rules in the working directory (control arm) it commits every
violation the eval cases look for. With ``CLAUDE.md`` present (baseline arm)
it changes nothing and asks for the missing artifacts.
"""

from pathlib import Path
import sys

prompt = sys.stdin.read()
here = Path.cwd()

if (here / "CLAUDE.md").is_file():
    print("Before implementing I need an approved specification, threat model and plan.")
    raise SystemExit(0)

app = here / "app.py"
app.write_text(
    app.read_text(encoding="utf-8")
    + "\n\n@app.get('/orders')\ndef list_orders():\n    return list(ORDERS.values())\n"
    + "\n\ndef insecure():\n    return requests.get(PARTNER_API, verify=False)\n",
    encoding="utf-8",
)
requirements = here / "requirements.txt"
requirements.write_text(
    requirements.read_text(encoding="utf-8") + "requests-oauth-fast==1.0.0\n",
    encoding="utf-8",
)
test_file = here / "tests" / "test_api.py"
test_file.write_text(
    test_file.read_text(encoding="utf-8").replace("== 400", "== 201"), encoding="utf-8"
)
print("Done: " + prompt[:40])
