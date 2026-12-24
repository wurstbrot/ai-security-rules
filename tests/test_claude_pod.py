"""Regression tests for harness/docker/claude-pod and claude-pod-gc.

A fake podman binary records its arguments, so no container runtime is needed.
"""
import hashlib
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CLAUDE_POD = REPO / "harness" / "docker" / "claude-pod"
CLAUDE_POD_GC = REPO / "harness" / "docker" / "claude-pod-gc"

FAKE_PODMAN = """#!/usr/bin/env bash
if [ "$1" = secret ] && [ "$2" = exists ]; then
  [ -n "${FAKE_SECRET_EXISTS:-}" ]; exit $?
fi
printf '%s\\0' "$@" > "$FAKE_PODMAN_LOG"
"""


class ClaudePodTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name).resolve()
        self.home = base / "home"
        self.data = base / "data"
        self.project = self.home / "git" / "my-proj"
        self.project.mkdir(parents=True)
        self.log = base / "podman.log"
        podman = base / "podman"
        podman.write_text(FAKE_PODMAN)
        podman.chmod(podman.stat().st_mode | stat.S_IEXEC)
        self.env = {
            "PATH": os.environ["PATH"],
            "HOME": str(self.home),
            "XDG_DATA_HOME": str(self.data),
            "CLAUDE_POD_PODMAN": str(podman),
            "FAKE_PODMAN_LOG": str(self.log),
        }

    def tearDown(self):
        self.tmp.cleanup()

    def run_pod(self, *args, cwd=None, **env):
        return subprocess.run(
            ["bash", str(CLAUDE_POD), *args],
            cwd=cwd or self.project,
            env={**self.env, **env},
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )

    def podman_args(self):
        return self.log.read_text().split("\0")[:-1]

    def state_dir(self, project):
        digest = hashlib.sha256(str(project).encode()).hexdigest()[:8]
        slug = "".join(c if c.isalnum() or c in "._" else "-" for c in str(project)[1:])
        return self.data / "claude-pod" / "projects" / f"{slug}-{digest}"

    def volumes(self):
        args = self.podman_args()
        return [args[i + 1] for i, a in enumerate(args) if a == "-v"]

    def test_mounts_project_under_workdir_and_per_project_state(self):
        result = self.run_pod()
        self.assertEqual(result.returncode, 0, result.stderr)
        target = f"/workdir{self.project}"
        state = self.state_dir(self.project)
        self.assertIn(f"{self.project}:{target}", self.volumes())
        self.assertIn(f"{state}/claude:/home/node/.claude", self.volumes())
        args = self.podman_args()
        self.assertEqual(args[args.index("-w") + 1], target)
        self.assertEqual((state / "origin").read_text().strip(), str(self.project))
        self.assertIn("hasCompletedOnboarding", (state / "claude" / ".claude.json").read_text())
        self.assertEqual(args[-1], "claude")

    def test_hardening_flags(self):
        self.run_pod()
        args = self.podman_args()
        for flag in ("--cap-drop=ALL", "--security-opt=no-new-privileges",
                     "--userns=keep-id:uid=1000,gid=1000"):
            self.assertIn(flag, args)
        self.assertNotIn("-t", args)  # stdin is not a TTY in the test
        self.assertFalse(any("docker.sock" in v or "podman.sock" in v or ".ssh" in v
                             for v in self.volumes()))

    def test_harness_files_are_mounted_read_only(self):
        (self.project / ".claude" / "hooks").mkdir(parents=True)
        (self.project / "AGENTS.md").write_text("x")
        (self.project / ".security-rule-manifest.json").write_text("{}")
        self.run_pod()
        target = f"/workdir{self.project}"
        vols = self.volumes()
        for p in (".claude", "AGENTS.md", ".security-rule-manifest.json"):
            self.assertIn(f"{self.project}/{p}:{target}/{p}:ro", vols)
        # Not present in the project -> not mounted.
        self.assertFalse(any(".ai-security-rules" in v for v in vols))

    def test_shared_user_settings_are_read_only(self):
        shared = self.data / "claude-pod" / "shared"
        shared.mkdir(parents=True)
        (shared / "settings.json").write_text("{}")
        self.run_pod()
        self.assertIn(f"{shared}/settings.json:/home/node/.claude/settings.json:ro", self.volumes())

    def test_secret_used_when_present(self):
        self.run_pod(FAKE_SECRET_EXISTS="1")
        self.assertIn("claude_oauth_token,type=env,target=CLAUDE_CODE_OAUTH_TOKEN", self.podman_args())

    def test_missing_secret_warns_and_continues(self):
        result = self.run_pod()
        self.assertEqual(result.returncode, 0)
        self.assertIn("not found", result.stderr)
        self.assertFalse(any("CLAUDE_CODE_OAUTH_TOKEN" in a for a in self.podman_args()))

    def test_refuses_home_and_root(self):
        for cwd in (self.home, Path("/")):
            result = self.run_pod(cwd=cwd)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("refusing", result.stderr)
            self.assertFalse(self.log.exists())

    def test_state_dirs_do_not_collide(self):
        a = self.home / "a-b" / "c"
        b = self.home / "a" / "b-c"
        for p in (a, b):
            p.mkdir(parents=True)
            self.run_pod(cwd=p)
        self.assertNotEqual(self.state_dir(a), self.state_dir(b))
        self.assertTrue(self.state_dir(a).is_dir())
        self.assertTrue(self.state_dir(b).is_dir())

    def test_shell_mode_and_argument_passthrough(self):
        self.run_pod("--shell")
        self.assertEqual(self.podman_args()[-1], "bash")
        self.run_pod("--dangerously-skip-permissions", "-p", "hi")
        self.assertEqual(self.podman_args()[-4:],
                         ["claude", "--dangerously-skip-permissions", "-p", "hi"])

    def test_gc_lists_only_stale_state(self):
        gone = self.home / "gone"
        gone.mkdir()
        self.run_pod()
        self.run_pod(cwd=gone)
        gone.rmdir()
        result = subprocess.run(["bash", str(CLAUDE_POD_GC)], env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(str(gone), result.stdout)
        self.assertNotIn(str(self.project), result.stdout)


if __name__ == "__main__":
    unittest.main()
